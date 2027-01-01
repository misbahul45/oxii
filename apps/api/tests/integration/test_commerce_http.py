from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.api.commerce_router import router as commerce_router
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.security import create_session_token
from oxii.modules.foundation.models import Customer, StockBalance, Supplier
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_commerce_http_flow_over_registry_paths() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            actor = await shop.provision_user()
            slug = shop.tenant.slug
            factory = async_sessionmaker(
                await db.connection(),
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            app = create_app()
            app.include_router(commerce_router, prefix="/api/v1")
            app.dependency_overrides[get_session_factory] = lambda: factory
            token = create_session_token(
                user_id=actor.user_id,
                tenant_id=actor.tenant_id,
                email=actor.email,
                role=actor.role,
                session_id=actor.session_id,
                secret=get_settings().session_secret_value,
                ttl_seconds=300,
            )
            headers = {"Authorization": f"Bearer {token}"}

            async def post(path: str, body: dict, key: str):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.post(
                        f"/api/v1{path}", json=body, headers={**headers, "Idempotency-Key": key}
                    )

            setup = await post(
                "/commerce/setup",
                {
                    "workspace_slug": slug,
                    "branches": [{"code": "HQ", "name": "HQ"}, {"code": "STORE", "name": "Store"}],
                    "suppliers": [{"code": "SUP-1", "name": "Supplier"}],
                    "customers": [{"code": "CUST-1", "name": "Customer"}],
                },
                key=str(uuid4()),
            )
            assert setup.status_code == 200, setup.text
            assert setup.json()["data"]["created"]["branches"] == 2

            product = await post(
                "/catalog/requests",
                {"workspace_slug": slug, "sku": "SKU-1", "name": "Coffee", "price": 15000},
                key=str(uuid4()),
            )
            assert product.status_code == 200, product.text
            product_id = product.json()["data"]["product_id"]
            db.add(
                StockBalance(
                    tenant_id=shop.tenant.id,
                    product_id=UUID(product_id),
                    quantity=Decimal(2),
                    reserved=Decimal(0),
                )
            )
            await db.flush()
            customer_id = str(
                (
                    await db.scalars(
                        select(Customer.id).where(Customer.tenant_id == shop.tenant.id)
                    )
                ).first()
            )
            supplier_id = str(
                (
                    await db.scalars(
                        select(Supplier.id).where(Supplier.tenant_id == shop.tenant.id)
                    )
                ).first()
            )

            order_key = str(uuid4())
            order_body = {
                "workspace_slug": slug,
                "customer_id": customer_id,
                "reference": "SO-HTTP-1",
                "items": [{"product_id": product_id, "quantity": 2}],
            }
            order = await post("/sales/requests", order_body, key=order_key)
            assert order.status_code == 200, order.text
            order_data = order.json()["data"]
            assert order_data["status"] == "confirmed"
            order_id = order_data["order_id"]

            replay = await post("/sales/requests", order_body, key=order_key)
            assert replay.status_code == 200
            assert replay.json()["data"]["order_id"] == order_id
            conflict = await post(
                "/sales/requests", {**order_body, "reference": "SO-HTTP-2"}, key=order_key
            )
            assert conflict.status_code == 409

            payment = await post(
                f"/orders/{order_id}/payments",
                {"workspace_slug": slug, "amount": 30000, "currency": "IDR"},
                key=str(uuid4()),
            )
            assert payment.status_code == 200, payment.text
            assert payment.json()["data"]["status"] == "paid"

            fulfill = await post(
                f"/orders/{order_id}/fulfillment",
                {"workspace_slug": slug, "proof": "DO-HTTP-1"},
                key=str(uuid4()),
            )
            assert fulfill.status_code == 200, fulfill.text
            assert fulfill.json()["data"]["status"] == "fulfilled"

            cancel = await post(
                f"/orders/{order_id}/cancel", {"workspace_slug": slug}, key=str(uuid4())
            )
            assert cancel.status_code == 409

            returned = await post(
                f"/orders/{order_id}/returns",
                {
                    "workspace_slug": slug,
                    "items": [{"product_id": product_id, "quantity": 1}],
                    "refund_amount": 15000,
                    "reason": "damaged",
                },
                key=str(uuid4()),
            )
            assert returned.status_code == 200, returned.text
            assert returned.json()["data"]["status"] == "refunded"

            archive = await post(
                f"/products/{product_id}/archive",
                {"workspace_slug": slug, "reason": "done"},
                key=str(uuid4()),
            )
            assert archive.status_code == 200, archive.text
            assert archive.json()["data"]["status"] == "archived"

            po = await post(
                "/procurement/requests",
                {
                    "workspace_slug": slug,
                    "supplier_id": supplier_id,
                    "items": [{"product_id": product_id, "quantity": 4, "unit_price": 9000}],
                },
                key=str(uuid4()),
            )
            assert po.status_code == 200, po.text
            po_id = po.json()["data"]["purchase_order_id"]
            assert po.json()["data"]["total"] == 36000

            receipt = await post(
                f"/purchase-orders/{po_id}/receipts",
                {
                    "workspace_slug": slug,
                    "items": [{"product_id": product_id, "received_quantity": 4}],
                },
                key=str(uuid4()),
            )
            assert receipt.status_code == 200, receipt.text
            assert receipt.json()["data"]["status"] == "received"

            reservation_id = order_data["reservations"][0]["reservation_id"]
            release = await post(
                f"/stock-reservations/{reservation_id}/release",
                {"workspace_slug": slug},
                key=str(uuid4()),
            )
            assert release.status_code == 409

            transfer = await post(
                "/stock-transfers",
                {
                    "workspace_slug": slug,
                    "product_id": product_id,
                    "quantity": 1,
                    "from_branch": "HQ",
                    "to_branch": "STORE",
                },
                key=str(uuid4()),
            )
            assert transfer.status_code == 200, transfer.text
            assert transfer.json()["data"]["status"] == "transferred"

            reconcile = await post(
                "/stock-reconciliations",
                {
                    "workspace_slug": slug,
                    "product_id": product_id,
                    "physical_count": 5,
                    "expected_quantity": 4,
                    "approved": True,
                },
                key=str(uuid4()),
            )
            assert reconcile.status_code == 200, reconcile.text
            assert reconcile.json()["data"]["difference"] == 1

            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                overview = await client.get(
                    "/api/v1/commerce", params={"workspace_slug": slug}, headers=headers
                )
                assert overview.status_code == 200, overview.text
                data = overview.json()["data"]
                for key in (
                    "products",
                    "orders",
                    "reservations",
                    "purchases",
                    "stock",
                    "branches",
                    "suppliers",
                ):
                    assert key in data, key
                assert data["orders"][0]["reference"] == "SO-HTTP-1"
                assert data["purchases"][0]["total"] == 36000
                assert data["stock"][0]["quantity"] == 5
                unauthenticated = await client.get(
                    "/api/v1/commerce", params={"workspace_slug": slug}
                )
                assert unauthenticated.status_code == 401
    finally:
        await engine.dispose()
