from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.modules.commerce.catalog import ArchiveProduct, RegisterProduct
from oxii.modules.commerce.inventory import (
    ReconcileStock,
    ReleaseReservation,
    ReserveStock,
    TransferStock,
)
from oxii.modules.commerce.procurement import CreatePurchaseOrder, RecordReceipt
from oxii.modules.commerce.sales import (
    CancelOrder,
    ConfirmOrder,
    FulfillOrder,
    RecordPayment,
    RecordReturn,
)
from oxii.modules.commerce.setup import SetupCommerce
from oxii.modules.commerce.snapshot import commerce_snapshot
from oxii.modules.foundation.models import (
    Branch,
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductPrice,
    StockBalance,
    StockMove,
    StockReservation,
    Supplier,
)
from oxii.modules.workspace.operations import perform
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def seed_product(
    db: AsyncSession, tenant_id, *, sku: str, price: int, stock: Decimal | None = None
) -> Product:
    product = Product(tenant_id=tenant_id, sku=sku, name=f"Product {sku}")
    db.add(product)
    await db.flush()
    db.add(
        ProductPrice(
            tenant_id=tenant_id,
            product_id=product.id,
            effective_at=datetime.now(UTC),
            amount=price,
        )
    )
    if stock is not None:
        db.add(
            StockBalance(
                tenant_id=tenant_id, product_id=product.id, quantity=stock, reserved=Decimal(0)
            )
        )
    await db.flush()
    return product


async def seed_customer(db: AsyncSession, tenant_id) -> Customer:
    customer = Customer(tenant_id=tenant_id, name="Walk-in", code=f"C-{uuid4().hex[:8]}")
    db.add(customer)
    await db.flush()
    return customer


async def balance_of(db: AsyncSession, tenant_id, product_id) -> StockBalance:
    balance = await db.scalar(
        select(StockBalance).where(
            StockBalance.tenant_id == tenant_id, StockBalance.product_id == product_id
        )
    )
    assert balance is not None
    return balance


async def test_setup_creates_first_use_master_data() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            fields = {
                "branches": [{"code": "HQ", "name": "Headquarters"}],
                "suppliers": [{"code": "SUP-1", "name": "Supplier One"}],
                "customers": [{"code": "CUST-1", "name": "Customer One"}],
            }
            key = str(uuid4())
            result = await shop.run("USER", SetupCommerce, key=key, **fields)
            assert result["created"] == {"branches": 1, "suppliers": 1, "customers": 1}
            assert result["branches"][0]["code"] == "HQ"
            assert await shop.run("USER", SetupCommerce, key=key, **fields) == result
            again = await shop.run("USER", SetupCommerce, **fields)
            assert again["created"] == {"branches": 0, "suppliers": 0, "customers": 0}
            assert (
                await db.scalar(select(Branch).where(Branch.tenant_id == shop.tenant.id).limit(1))
                is not None
            )
            assert (
                await db.scalar(
                    select(Supplier).where(Supplier.tenant_id == shop.tenant.id).limit(1)
                )
                is not None
            )
            assert (
                await db.scalar(
                    select(Customer).where(Customer.tenant_id == shop.tenant.id).limit(1)
                )
                is not None
            )
    finally:
        await engine.dispose()


async def test_register_product_and_duplicate_sku_conflict() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            key = str(uuid4())
            created = await shop.run(
                "USER", RegisterProduct, key=key, sku="SKU-1", name="Coffee", price=15000
            )
            assert created["status"] == "active"
            assert created["price"] == 15000
            assert (
                await shop.run(
                    "USER", RegisterProduct, key=key, sku="SKU-1", name="Coffee", price=15000
                )
                == created
            )
            with pytest.raises(ValueError, match="SKU"):
                await shop.run("USER", RegisterProduct, sku="SKU-1", name="Duplicate")
            with pytest.raises(IdempotencyConflictError):
                await shop.run("USER", RegisterProduct, key=key, sku="SKU-2", name="Other")
    finally:
        await engine.dispose()


async def test_confirm_order_snapshots_price_and_reserves_stock() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=15000, stock=Decimal(2)
            )
            customer = await seed_customer(db, shop.tenant.id)
            fields = {
                "customer_id": str(customer.id),
                "reference": "SO-1",
                "items": [{"product_id": str(product.id), "quantity": 2}],
            }
            key = str(uuid4())
            result = await shop.run("USER", ConfirmOrder, key=key, **fields)
            assert result["status"] == "confirmed"
            assert result["total"] == 30000
            assert result["items"][0]["unit_price"] == 15000
            assert result["reservations"][0]["status"] == "active"
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.reserved == Decimal(2)
            assert balance.quantity - balance.reserved == Decimal(0)
            assert await shop.run("USER", ConfirmOrder, key=key, **fields) == result
            with pytest.raises(ValueError, match="stock"):
                await shop.run(
                    "USER",
                    ConfirmOrder,
                    customer_id=str(customer.id),
                    reference="SO-2",
                    items=[{"product_id": str(product.id), "quantity": 3}],
                )
            assert (await balance_of(db, shop.tenant.id, product.id)).reserved == Decimal(2)
            assert (
                await db.scalar(
                    select(Order).where(
                        Order.tenant_id == shop.tenant.id, Order.reference == "SO-2"
                    )
                )
                is None
            )
    finally:
        await engine.dispose()


async def test_cancel_order_releases_reservation_once() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(2)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 2}],
            )
            order_id = order["order_id"]
            key = str(uuid4())
            cancelled = await shop.run(
                "USER", CancelOrder, key=key, order_id=order_id, reason="buyer request"
            )
            assert cancelled["status"] == "cancelled"
            assert len(cancelled["released"]) == 1
            assert (
                await shop.run(
                    "USER", CancelOrder, key=key, order_id=order_id, reason="buyer request"
                )
                == cancelled
            )
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.reserved == Decimal(0)
            reservation = await db.scalar(
                select(StockReservation).where(StockReservation.tenant_id == shop.tenant.id)
            )
            assert reservation is not None and reservation.status == "released"
            with pytest.raises(ValueError):
                await shop.run("USER", CancelOrder, order_id=order_id)
    finally:
        await engine.dispose()


async def test_payment_must_match_order_balance() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=10000, stock=Decimal(5)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 3}],
            )
            order_id = order["order_id"]
            partial = await shop.run(
                "USER", RecordPayment, order_id=order_id, amount=10000, currency="IDR"
            )
            assert partial["status"] == "partially_paid"
            assert partial["balance"] == 20000
            assert partial["currency"] == "IDR"
            with pytest.raises(ValueError, match="balance"):
                await shop.run(
                    "USER", RecordPayment, order_id=order_id, amount=25000, currency="IDR"
                )
            paid = await shop.run(
                "USER", RecordPayment, order_id=order_id, amount=20000, currency="IDR"
            )
            assert paid["status"] == "paid"
            assert paid["balance"] == 0
            assert (
                await db.scalar(
                    select(Payment).where(
                        Payment.tenant_id == shop.tenant.id, Payment.order_id == order_id
                    )
                )
                is not None
            )
    finally:
        await engine.dispose()


async def test_fulfillment_requires_payment_and_consumes_stock() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=10000, stock=Decimal(2)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 2}],
            )
            order_id = order["order_id"]
            with pytest.raises(ValueError, match="paid"):
                await shop.run("USER", FulfillOrder, order_id=order_id, proof="DO-1")
            await shop.run("USER", RecordPayment, order_id=order_id, amount=20000, currency="IDR")
            fulfilled = await shop.run("USER", FulfillOrder, order_id=order_id, proof="DO-1")
            assert fulfilled["status"] == "fulfilled"
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.quantity == Decimal(0)
            assert balance.reserved == Decimal(0)
            reservation = await db.scalar(
                select(StockReservation).where(StockReservation.tenant_id == shop.tenant.id)
            )
            assert reservation is not None and reservation.status == "consumed"
            with pytest.raises(ValueError):
                await shop.run("USER", FulfillOrder, order_id=order_id, proof="DO-2")
    finally:
        await engine.dispose()


async def test_return_requires_fulfilled_order_and_caps_refund() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=10000, stock=Decimal(2)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 2}],
            )
            order_id = order["order_id"]
            with pytest.raises(ValueError, match="fulfilled"):
                await shop.run(
                    "USER",
                    RecordReturn,
                    order_id=order_id,
                    items=[{"product_id": str(product.id), "quantity": 1}],
                    refund_amount=10000,
                    reason="damaged",
                )
            await shop.run("USER", RecordPayment, order_id=order_id, amount=20000, currency="IDR")
            await shop.run("USER", FulfillOrder, order_id=order_id, proof="DO-1")
            with pytest.raises(ValueError, match="Refund"):
                await shop.run(
                    "USER",
                    RecordReturn,
                    order_id=order_id,
                    items=[{"product_id": str(product.id), "quantity": 1}],
                    refund_amount=30000,
                    reason="damaged",
                )
            returned = await shop.run(
                "USER",
                RecordReturn,
                order_id=order_id,
                items=[{"product_id": str(product.id), "quantity": 1}],
                refund_amount=10000,
                reason="damaged",
            )
            assert returned["status"] == "refunded"
            assert returned["refund_amount"] == 10000
            snapshot = await commerce_snapshot(db, await shop.actor("USER"), shop.tenant.slug)
            sale = snapshot["orders"][0]
            assert sale["proof"] == "DO-1"
            assert sale["payments"][0]["amount"] == 20000
            assert sale["returns"][0]["refund_amount"] == 10000
            for qty, amount, error in [(2, 10000, "quantity"), (1, 11000, "Refund")]:
                with pytest.raises(ValueError, match=error):
                    await shop.run(
                        "USER",
                        RecordReturn,
                        order_id=order_id,
                        items=[{"product_id": str(product.id), "quantity": qty}],
                        refund_amount=amount,
                        reason="second return",
                    )
    finally:
        await engine.dispose()


async def test_archive_product_blocked_by_open_order() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(2)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 1}],
            )
            with pytest.raises(ValueError, match="open orders"):
                await shop.run("USER", ArchiveProduct, product_id=str(product.id))
            await shop.run("USER", CancelOrder, order_id=order["order_id"])
            archived = await shop.run("USER", ArchiveProduct, product_id=str(product.id))
            assert archived["status"] == "archived"
            with pytest.raises(ValueError, match="archived"):
                await shop.run(
                    "USER",
                    ConfirmOrder,
                    customer_id=str(customer.id),
                    reference="SO-2",
                    items=[{"product_id": str(product.id), "quantity": 1}],
                )
    finally:
        await engine.dispose()


async def test_reserve_and_release_reservation() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(1)
            )
            customer = await seed_customer(db, shop.tenant.id)
            order = Order(
                tenant_id=shop.tenant.id,
                customer_id=customer.id,
                reference=f"SO-{uuid4().hex[:8]}",
                status="draft",
            )
            db.add(order)
            await db.flush()
            item = OrderItem(
                tenant_id=shop.tenant.id,
                order_id=order.id,
                product_id=product.id,
                quantity=Decimal(1),
                unit_price=Decimal(1000),
            )
            db.add(item)
            await db.flush()
            spare_order = Order(
                tenant_id=shop.tenant.id,
                customer_id=customer.id,
                reference=f"SO-{uuid4().hex[:8]}",
                status="draft",
            )
            db.add(spare_order)
            await db.flush()
            spare = OrderItem(
                tenant_id=shop.tenant.id,
                order_id=spare_order.id,
                product_id=product.id,
                quantity=Decimal(1),
                unit_price=Decimal(1000),
            )
            db.add(spare)
            await db.flush()
            key = str(uuid4())
            reserved = await shop.run(
                "USER",
                ReserveStock,
                key=key,
                order_item_id=str(item.id),
                quantity=1,
                expected_available=1,
            )
            assert reserved["status"] == "reserved"
            assert reserved["available"] == 0
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.reserved == Decimal(1)
            with pytest.raises(ValueError):
                await shop.run("USER", ReserveStock, order_item_id=str(item.id), quantity=1)
            with pytest.raises(ValueError, match="changed"):
                await shop.run(
                    "USER",
                    ReserveStock,
                    order_item_id=str(spare.id),
                    quantity=1,
                    expected_available=5,
                )
            release_key = str(uuid4())
            released = await shop.run(
                "USER",
                ReleaseReservation,
                key=release_key,
                reservation_id=reserved["reservation_id"],
            )
            assert released["status"] == "released"
            assert released["available"] == 1
            assert (
                await shop.run(
                    "USER",
                    ReleaseReservation,
                    key=release_key,
                    reservation_id=reserved["reservation_id"],
                )
                == released
            )
            with pytest.raises(ValueError):
                await shop.run(
                    "USER", ReleaseReservation, reservation_id=reserved["reservation_id"]
                )
    finally:
        await engine.dispose()


async def test_transfer_stock_keeps_history_balanced() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            await shop.run(
                "USER",
                SetupCommerce,
                branches=[{"code": "HQ", "name": "HQ"}, {"code": "STORE", "name": "Store"}],
            )
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(5)
            )
            transferred = await shop.run(
                "USER",
                TransferStock,
                product_id=str(product.id),
                quantity=2,
                from_branch="HQ",
                to_branch="STORE",
            )
            assert transferred["status"] == "transferred"
            assert transferred["available"] == 5
            snapshot = await commerce_snapshot(db, await shop.actor("USER"), shop.tenant.slug)
            assert snapshot["stock"][0]["locations"] == [
                {"code": "HQ", "quantity": 3},
                {"code": "STORE", "quantity": 2},
            ]
            for source, target, qty in [("HQ", "STORE", 4), ("STORE", "HQ", 3)]:
                with pytest.raises(ValueError, match="stock"):
                    await shop.run(
                        "USER",
                        TransferStock,
                        product_id=str(product.id),
                        quantity=qty,
                        from_branch=source,
                        to_branch=target,
                    )
            moves = (
                await db.scalars(select(StockMove).where(StockMove.tenant_id == shop.tenant.id))
            ).all()
            assert len(moves) == 2
            assert sum(move.quantity for move in moves) == Decimal(0)
            with pytest.raises(ValueError, match="branch"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=1,
                    from_branch="HQ",
                    to_branch="MISSING",
                )
            with pytest.raises(ValueError):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=1,
                    from_branch="HQ",
                    to_branch="HQ",
                )
            with pytest.raises(ValueError, match="stock"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=99,
                    from_branch="HQ",
                    to_branch="STORE",
                )
    finally:
        await engine.dispose()


async def test_reconcile_stock_tracks_adjustment() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(5)
            )
            with pytest.raises(ValueError, match="approval"):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=str(product.id),
                    physical_count=3,
                    expected_quantity=5,
                    approved=False,
                )
            with pytest.raises(ValueError, match="changed"):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=str(product.id),
                    physical_count=3,
                    expected_quantity=4,
                    approved=True,
                )
            reconciled = await shop.run(
                "USER",
                ReconcileStock,
                product_id=str(product.id),
                physical_count=3,
                expected_quantity=5,
                approved=True,
            )
            assert reconciled["status"] == "reconciled"
            assert reconciled["difference"] == -2
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.quantity == Decimal(3)
            move = await db.scalar(select(StockMove).where(StockMove.tenant_id == shop.tenant.id))
            assert move is not None and move.quantity == Decimal(-2)
    finally:
        await engine.dispose()


async def test_purchase_order_and_partial_receipts() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            await shop.run("USER", SetupCommerce, suppliers=[{"code": "SUP-1", "name": "Supplier"}])
            supplier = await db.scalar(select(Supplier).where(Supplier.tenant_id == shop.tenant.id))
            assert supplier is not None
            product = await seed_product(db, shop.tenant.id, sku="SKU-1", price=1000)
            with pytest.raises(ValueError, match="positive"):
                await shop.run(
                    "USER",
                    CreatePurchaseOrder,
                    supplier_id=str(supplier.id),
                    items=[{"product_id": str(product.id), "quantity": 0, "unit_price": 1000}],
                )
            order = await shop.run(
                "USER",
                CreatePurchaseOrder,
                supplier_id=str(supplier.id),
                items=[{"product_id": str(product.id), "quantity": 5, "unit_price": 1000}],
            )
            assert order["status"] == "ordered"
            assert order["total"] == 5000
            assert (
                await db.scalar(
                    select(StockBalance).where(StockBalance.tenant_id == shop.tenant.id)
                )
                is None
            )
            po_id = order["purchase_order_id"]
            partial = await shop.run(
                "USER",
                RecordReceipt,
                purchase_order_id=po_id,
                items=[{"product_id": str(product.id), "received_quantity": 2}],
            )
            assert partial["status"] == "partially_received"
            assert partial["items"][0]["remaining"] == 3
            balance = await balance_of(db, shop.tenant.id, product.id)
            assert balance.quantity == Decimal(2)
            with pytest.raises(ValueError, match="exceeds"):
                await shop.run(
                    "USER",
                    RecordReceipt,
                    purchase_order_id=po_id,
                    items=[{"product_id": str(product.id), "received_quantity": 4}],
                )
            done = await shop.run(
                "USER",
                RecordReceipt,
                purchase_order_id=po_id,
                items=[{"product_id": str(product.id), "received_quantity": 3}],
            )
            assert done["status"] == "received"
            assert (await balance_of(db, shop.tenant.id, product.id)).quantity == Decimal(5)
    finally:
        await engine.dispose()


async def test_snapshot_returns_named_lists_and_is_tenant_scoped() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop, other = Shop(db), Shop(db)
            await shop.provision_user()
            await other.provision_user()
            await shop.run(
                "USER",
                SetupCommerce,
                branches=[{"code": "HQ", "name": "HQ"}],
                suppliers=[{"code": "SUP-1", "name": "Supplier"}],
                customers=[{"code": "CUST-1", "name": "Customer"}],
            )
            product = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=15000, stock=Decimal(2)
            )
            customer = await db.scalar(select(Customer).where(Customer.tenant_id == shop.tenant.id))
            assert customer is not None
            order = await shop.run(
                "USER",
                ConfirmOrder,
                customer_id=str(customer.id),
                reference="SO-1",
                items=[{"product_id": str(product.id), "quantity": 2}],
            )
            actor = await shop.actor("USER")
            data = await commerce_snapshot(db, actor, shop.tenant.slug)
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
            assert data["products"][0]["sku"] == "SKU-1"
            assert data["products"][0]["price"] == 15000
            assert data["orders"][0]["reference"] == "SO-1"
            assert data["orders"][0]["status"] == "confirmed"
            assert data["reservations"][0]["status"] == "active"
            assert data["stock"][0]["available"] == 0
            assert data["branches"][0]["code"] == "HQ"
            assert data["suppliers"][0]["code"] == "SUP-1"
            other_actor = await other.actor("USER")
            other_data = await commerce_snapshot(db, other_actor, other.tenant.slug)
            assert other_data["products"] == []
            assert other_data["orders"] == []
            with pytest.raises(ForbiddenError):
                await commerce_snapshot(db, other_actor, shop.tenant.slug)
            assert order["order_id"]
    finally:
        await engine.dispose()


async def test_cross_tenant_objects_are_forbidden() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop, other = Shop(db), Shop(db)
            await shop.provision_user()
            await other.provision_user()
            foreign = await seed_product(
                db, shop.tenant.id, sku="SKU-1", price=1000, stock=Decimal(1)
            )
            foreign_customer = await seed_customer(db, shop.tenant.id)
            with pytest.raises(ForbiddenError):
                await other.run(
                    "USER",
                    ConfirmOrder,
                    customer_id=str(foreign_customer.id),
                    reference="SO-X",
                    items=[{"product_id": str(foreign.id), "quantity": 1}],
                )
            with pytest.raises(ForbiddenError):
                await other.run("USER", ArchiveProduct, product_id=str(foreign.id))
            with pytest.raises(ForbiddenError):
                await other.run(
                    "USER",
                    TransferStock,
                    product_id=str(foreign.id),
                    quantity=1,
                    from_branch="A",
                    to_branch="B",
                )
    finally:
        await engine.dispose()


async def test_non_owner_role_is_forbidden() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            await shop.actor("member")
            product = await seed_product(db, shop.tenant.id, sku="SKU-1", price=1000)
            with pytest.raises(ForbiddenError):
                await shop.run("member", RegisterProduct, sku="SKU-2", name="Nope")
            assert product.sku == "SKU-1"
    finally:
        await engine.dispose()


async def test_perform_entrypoint_matches_shop_run() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            actor = await shop.provision_user()
            command = RegisterProduct.model_validate(
                {"workspace_slug": shop.tenant.slug, "sku": "SKU-9", "name": "Tea"}
            )
            async with db.begin_nested():
                result = await perform(db, actor, command, str(uuid4()))
            assert result["status"] == "active"
            assert result["price"] is None
    finally:
        await engine.dispose()
