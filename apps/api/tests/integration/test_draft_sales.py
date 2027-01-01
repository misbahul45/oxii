from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.audit.models import AuditLog
from oxii.modules.commerce.catalog import RegisterProduct
from oxii.modules.commerce.drafts import ConfirmDraft, SaveDraft
from oxii.modules.commerce.inventory import ReconcileStock, ReleaseReservation, ReserveStock
from oxii.modules.commerce.sales import RecordPayment
from oxii.modules.commerce.snapshot import commerce_snapshot
from oxii.modules.growth.customers import RegisterCustomer
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_draft_is_not_paid_and_manual_reservation_counts_once() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await db.flush()
            actor = await shop.provision_user()
            customer = await shop.run("USER", RegisterCustomer, name="Shopper", code="C1")
            product = await shop.run("USER", RegisterProduct, name="Tea", sku="TEA", price=12500)
            sku = product["product_id"]
            await shop.run(
                "USER",
                ReconcileStock,
                product_id=sku,
                physical_count=2,
                expected_quantity=0,
                approved=True,
            )
            draft = await shop.run(
                "USER",
                SaveDraft,
                customer_id=customer["customer_id"],
                reference="A1",
                items=[{"product_id": sku, "quantity": 2}],
            )
            order_id = UUID(draft["order_id"])
            with pytest.raises(ValueError):
                await shop.run("USER", RecordPayment, order_id=order_id, amount=25000)
            data = await commerce_snapshot(db, actor, shop.tenant.slug)
            assert data["customers"][0]["name"] == "Shopper"
            item = data["orders"][0]["items"][0]["id"]
            reservation = await shop.run(
                "USER", ReserveStock, order_item_id=item, quantity=1, expected_available=2
            )
            await shop.run("USER", ReleaseReservation, reservation_id=reservation["reservation_id"])
            with pytest.raises(ValueError, match="quantity"):
                await shop.run("USER", ReserveStock, order_item_id=item, quantity=3)
            await shop.run("USER", ReserveStock, order_item_id=item, quantity=2)
            key = str(uuid4())
            result = await shop.run("USER", ConfirmDraft, key=key, order_id=order_id)
            assert result["total"] == 25000
            assert await shop.run("USER", ConfirmDraft, key=key, order_id=order_id) == result
            data = await commerce_snapshot(db, actor, shop.tenant.slug)
            assert data["stock"][0]["reserved"] == 2
            entries = (
                await db.scalars(
                    select(AuditLog).where(
                        AuditLog.tenant_id == shop.tenant.id, AuditLog.action == "ConfirmDraft"
                    )
                )
            ).all()
            assert len(entries) == 1
            assert entries[0].details and entries[0].details["event"] == "sales.confirmed.v1"
            with pytest.raises(ValueError):
                await shop.run("USER", ReserveStock, order_item_id=item, quantity=3)
            with pytest.raises(ValueError):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=sku,
                    physical_count=1,
                    expected_quantity=2,
                    approved=True,
                )
    finally:
        await engine.dispose()
