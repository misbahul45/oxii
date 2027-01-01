from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.accounts.models import Tenant
from oxii.modules.analytics.metrics import ComputeMetric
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
from oxii.modules.foundation.models import (
    Customer,
    FinancialAccount,
    FinancialTransaction,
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
from oxii.modules.growth.campaigns import ApproveCampaign, DraftCampaign
from oxii.modules.growth.customers import RegisterCustomer, UpdateCustomerContact
from oxii.modules.growth.inbox import LinkConversation
from oxii.modules.insights.digital_twin import CompareSnapshots, FreezeBusinessSnapshot
from oxii.modules.insights.finance import PostExpense
from oxii.modules.insights.outcome import RecordOutcomeFeedback
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import ConfigureWorkspace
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


async def seed_customer(db: AsyncSession, tenant_id, code: str | None = None) -> Customer:
    customer = Customer(tenant_id=tenant_id, name="Walk-in", code=code or f"C-{uuid4().hex[:8]}")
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


async def count_rows(db: AsyncSession, model, tenant_id) -> int:
    return (
        await db.scalar(select(func.count()).select_from(model).where(model.tenant_id == tenant_id))
    ) or 0


async def confirmed_order(shop: Shop, db: AsyncSession, product: Product, customer: Customer, **kw):
    fields = {
        "customer_id": str(customer.id),
        "reference": kw.get("reference", f"SO-{uuid4().hex[:8]}"),
        "items": [
            {"product_id": str(product.id), "quantity": kw.get("quantity", 2)},
        ],
    }
    return await shop.run("USER", ConfirmOrder, **fields)


async def test_confirm_order_multi_item_atomic_when_second_item_short() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            rich = await seed_product(db, tenant, sku="RICH", price=1000, stock=Decimal(5))
            poor = await seed_product(db, tenant, sku="POOR", price=2000, stock=Decimal(1))
            customer = await seed_customer(db, tenant)
            with pytest.raises(ValueError, match="stock"):
                await shop.run(
                    "USER",
                    ConfirmOrder,
                    customer_id=str(customer.id),
                    reference=f"SO-{uuid4().hex[:8]}",
                    items=[
                        {"product_id": str(rich.id), "quantity": 2},
                        {"product_id": str(poor.id), "quantity": 2},
                    ],
                )
            assert (await count_rows(db, Order, tenant)) == 0
            assert (await count_rows(db, StockReservation, tenant)) == 0
            assert (await balance_of(db, tenant, rich.id)).reserved == Decimal(0)
            assert (await balance_of(db, tenant, poor.id)).reserved == Decimal(0)
            with pytest.raises(ValueError, match="Duplicate"):
                await shop.run(
                    "USER",
                    ConfirmOrder,
                    customer_id=str(customer.id),
                    reference=f"SO-{uuid4().hex[:8]}",
                    items=[
                        {"product_id": str(rich.id), "quantity": 1},
                        {"product_id": str(rich.id), "quantity": 1},
                    ],
                )
            assert (await count_rows(db, Order, tenant)) == 0
    finally:
        await engine.dispose()


async def test_cancel_rejects_fulfilled_and_paid_orders_without_side_effects() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=10000, stock=Decimal(3))
            customer = await seed_customer(db, tenant)
            paid_order = await confirmed_order(shop, db, product, customer, quantity=1)
            await shop.run("USER", RecordPayment, order_id=paid_order["order_id"], amount=10000)
            with pytest.raises(ValueError, match="Paid orders"):
                await shop.run("USER", CancelOrder, order_id=paid_order["order_id"])
            balance = await balance_of(db, tenant, product.id)
            assert balance.reserved == Decimal(1)
            reservation = await db.scalar(
                select(StockReservation).where(StockReservation.tenant_id == tenant)
            )
            assert reservation is not None and reservation.status == "active"

            fulfilled_order = await confirmed_order(shop, db, product, customer, quantity=1)
            await shop.run(
                "USER", RecordPayment, order_id=fulfilled_order["order_id"], amount=10000
            )
            await shop.run(
                "USER", FulfillOrder, order_id=fulfilled_order["order_id"], proof="resi-1"
            )
            with pytest.raises(ValueError):
                await shop.run("USER", CancelOrder, order_id=fulfilled_order["order_id"])
            order = await db.scalar(
                select(Order).where(
                    Order.tenant_id == tenant, Order.id == fulfilled_order["order_id"]
                )
            )
            assert order is not None and order.status == "fulfilled"
            balance = await balance_of(db, tenant, product.id)
            assert balance.quantity == Decimal(2)
            assert balance.reserved == Decimal(1)
    finally:
        await engine.dispose()


async def test_payment_rejects_overpay_and_duplicate_reference_atomically() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=10000, stock=Decimal(5))
            customer = await seed_customer(db, tenant)
            order = await confirmed_order(shop, db, product, customer, quantity=2)
            order_id = order["order_id"]
            await shop.run("USER", RecordPayment, order_id=order_id, amount=5000, reference="PAY-1")
            with pytest.raises(ValueError, match="exceeds"):
                await shop.run(
                    "USER", RecordPayment, order_id=order_id, amount=16000, reference="PAY-2"
                )
            with pytest.raises(ValueError, match="reference"):
                await shop.run(
                    "USER", RecordPayment, order_id=order_id, amount=100, reference="PAY-1"
                )
            assert (await count_rows(db, Payment, tenant)) == 1
            paid = await shop.run(
                "USER", RecordPayment, order_id=order_id, amount=15000, reference="PAY-3"
            )
            assert paid["status"] == "paid"
            assert paid["balance"] == 0
            assert (await count_rows(db, Payment, tenant)) == 2
    finally:
        await engine.dispose()


async def test_return_requires_fulfilled_order_and_caps_cumulative_quantity() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=10000, stock=Decimal(5))
            customer = await seed_customer(db, tenant)
            order = await confirmed_order(shop, db, product, customer, quantity=2)
            order_id = order["order_id"]
            with pytest.raises(ValueError, match="fulfilled"):
                await shop.run(
                    "USER",
                    RecordReturn,
                    order_id=order_id,
                    items=[{"product_id": str(product.id), "quantity": 1}],
                    refund_amount=0,
                    reason="dini",
                )
            await shop.run("USER", RecordPayment, order_id=order_id, amount=20000)
            await shop.run("USER", FulfillOrder, order_id=order_id, proof="resi-1")
            first = await shop.run(
                "USER",
                RecordReturn,
                order_id=order_id,
                items=[{"product_id": str(product.id), "quantity": 1}],
                refund_amount=10000,
                reason="rusak",
            )
            assert first["status"] == "refunded"
            with pytest.raises(ValueError, match="exceeds"):
                await shop.run(
                    "USER",
                    RecordReturn,
                    order_id=order_id,
                    items=[{"product_id": str(product.id), "quantity": 2}],
                    refund_amount=0,
                    reason="coba lagi",
                )
            with pytest.raises(ValueError, match="Refund"):
                await shop.run(
                    "USER",
                    RecordReturn,
                    order_id=order_id,
                    items=[{"product_id": str(product.id), "quantity": 1}],
                    refund_amount=15000,
                    reason="lebih",
                )
            returns = await db.scalars(
                select(WorkspaceRecord).where(
                    WorkspaceRecord.tenant_id == tenant, WorkspaceRecord.kind == "return"
                )
            )
            assert len(returns.all()) == 1
    finally:
        await engine.dispose()


async def test_fulfillment_requires_full_payment_and_is_not_repeatable() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=10000, stock=Decimal(2))
            customer = await seed_customer(db, tenant)
            order = await confirmed_order(shop, db, product, customer, quantity=2)
            order_id = order["order_id"]
            with pytest.raises(ValueError, match="not fully paid"):
                await shop.run("USER", FulfillOrder, order_id=order_id, proof="resi-1")
            key = str(uuid4())
            await shop.run("USER", RecordPayment, order_id=order_id, amount=20000)
            done = await shop.run("USER", FulfillOrder, key=key, order_id=order_id, proof="resi-1")
            assert done["status"] == "fulfilled"
            assert (
                await shop.run("USER", FulfillOrder, key=key, order_id=order_id, proof="resi-1")
                == done
            )
            with pytest.raises(ValueError, match="already fulfilled"):
                await shop.run("USER", FulfillOrder, order_id=order_id, proof="resi-2")
            balance = await balance_of(db, tenant, product.id)
            assert balance.quantity == Decimal(0)
            assert balance.reserved == Decimal(0)
            reservation = await db.scalar(
                select(StockReservation).where(StockReservation.tenant_id == tenant)
            )
            assert reservation is not None and reservation.status == "consumed"
            with pytest.raises(ValueError, match=r"released|active"):
                await shop.run("USER", ReleaseReservation, reservation_id=str(reservation.id))
            with pytest.raises(ValueError):
                await shop.run(
                    "USER",
                    ReserveStock,
                    order_item_id=str(
                        (
                            await db.scalar(
                                select(OrderItem).where(
                                    OrderItem.tenant_id == tenant, OrderItem.order_id == order_id
                                )
                            )
                        ).id
                    ),
                    quantity=1,
                )
    finally:
        await engine.dispose()


async def test_transfer_and_reconcile_reject_invalid_operations_without_moves() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=1000, stock=Decimal(4))
            await shop.run(
                "USER",
                SetupCommerce,
                branches=[{"code": "A", "name": "Alpha"}, {"code": "B", "name": "Beta"}],
            )
            with pytest.raises(ValueError, match="differ"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=1,
                    from_branch="A",
                    to_branch="A",
                )
            with pytest.raises(ValueError, match="Unknown branch"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=1,
                    from_branch="A",
                    to_branch="ZZ",
                )
            with pytest.raises(ValueError, match="Insufficient available stock"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=5,
                    from_branch="A",
                    to_branch="B",
                )
            assert (await count_rows(db, StockMove, tenant)) == 0
            moved = await shop.run(
                "USER",
                TransferStock,
                product_id=str(product.id),
                quantity=2,
                from_branch="A",
                to_branch="B",
            )
            assert moved["status"] == "transferred"
            with pytest.raises(ValueError, match="Insufficient stock at source branch"):
                await shop.run(
                    "USER",
                    TransferStock,
                    product_id=str(product.id),
                    quantity=3,
                    from_branch="B",
                    to_branch="A",
                )
            moves = (
                await db.scalars(
                    select(StockMove.quantity).where(
                        StockMove.tenant_id == tenant,
                        StockMove.reference.like(f"transfer:{moved['transfer_id']}%"),
                    )
                )
            ).all()
            assert sum(moves, Decimal(0)) == Decimal(0)
            assert (await balance_of(db, tenant, product.id)).quantity == Decimal(4)
            with pytest.raises(ValueError, match="approval"):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=str(product.id),
                    physical_count=5,
                    expected_quantity=4,
                    approved=False,
                )
            with pytest.raises(ValueError, match="changed"):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=str(product.id),
                    physical_count=5,
                    expected_quantity=3,
                    approved=True,
                )
            customer = await seed_customer(db, tenant)
            draft = Order(
                tenant_id=tenant,
                customer_id=customer.id,
                reference=f"SO-{uuid4().hex[:8]}",
                status="draft",
            )
            db.add(draft)
            await db.flush()
            draft_item = OrderItem(
                tenant_id=tenant,
                order_id=draft.id,
                product_id=product.id,
                quantity=Decimal(1),
                unit_price=Decimal(1000),
            )
            db.add(draft_item)
            await db.flush()
            reserved = await shop.run(
                "USER",
                ReserveStock,
                order_item_id=str(draft_item.id),
                quantity=1,
                expected_available=4,
            )
            assert reserved["status"] == "reserved"
            with pytest.raises(ValueError, match="dicadangkan"):
                await shop.run(
                    "USER",
                    ReconcileStock,
                    product_id=str(product.id),
                    physical_count=0,
                    expected_quantity=4,
                    approved=True,
                )
            reconciled = await shop.run(
                "USER",
                ReconcileStock,
                product_id=str(product.id),
                physical_count=6,
                expected_quantity=4,
                approved=True,
            )
            assert reconciled["difference"] == 2
            balance = await balance_of(db, tenant, product.id)
            assert balance.quantity == Decimal(6)
            assert balance.reserved == Decimal(1)
            moves_after = await db.scalars(
                select(StockMove).where(
                    StockMove.tenant_id == tenant, StockMove.reference.like("reconciliation:%")
                )
            )
            assert len(moves_after.all()) == 1
    finally:
        await engine.dispose()


async def test_partial_receipt_over_order_leaves_stock_untouched() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            product = await seed_product(db, tenant, sku="SKU-1", price=5000, stock=Decimal(0))
            supplier = Supplier(tenant_id=tenant, code="SUP", name="Supplier")
            db.add(supplier)
            await db.flush()
            po = await shop.run(
                "USER",
                CreatePurchaseOrder,
                supplier_id=str(supplier.id),
                items=[{"product_id": str(product.id), "quantity": 5, "unit_price": 3000}],
            )
            assert (await balance_of(db, tenant, product.id)).quantity == Decimal(0)
            po_id = po["purchase_order_id"]
            first = await shop.run(
                "USER",
                RecordReceipt,
                purchase_order_id=po_id,
                items=[{"product_id": str(product.id), "received_quantity": 2}],
            )
            assert first["status"] == "partially_received"
            assert first["items"][0]["remaining"] == 3
            assert (await balance_of(db, tenant, product.id)).quantity == Decimal(2)
            with pytest.raises(ValueError, match="exceeds"):
                await shop.run(
                    "USER",
                    RecordReceipt,
                    purchase_order_id=po_id,
                    items=[{"product_id": str(product.id), "received_quantity": 4}],
                )
            assert (await balance_of(db, tenant, product.id)).quantity == Decimal(2)
            done = await shop.run(
                "USER",
                RecordReceipt,
                purchase_order_id=po_id,
                items=[{"product_id": str(product.id), "received_quantity": 3}],
            )
            assert done["status"] == "received"
            assert (await balance_of(db, tenant, product.id)).quantity == Decimal(5)
    finally:
        await engine.dispose()


async def test_finance_and_insights_guard_missing_setup_and_cross_tenant() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            other = Tenant(name="Other", slug=str(uuid4()))
            db.add(other)
            await db.flush()
            foreign_account = FinancialAccount(tenant_id=other.id, code="X", name="Foreign")
            db.add(foreign_account)
            await db.flush()
            with pytest.raises(ValueError, match="settings"):
                await shop.run("USER", ComputeMetric, day=datetime.now(UTC).date())
            with pytest.raises(ForbiddenError):
                await shop.run(
                    "USER",
                    PostExpense,
                    account_id=str(foreign_account.id),
                    reference="EXP-X",
                    amount=1000,
                )
            await shop.run("USER", ConfigureWorkspace, timezone="UTC")
            account = FinancialAccount(tenant_id=tenant, code="CASH", name="Cash")
            db.add(account)
            await db.flush()
            await shop.run(
                "USER", PostExpense, account_id=str(account.id), reference="EXP-1", amount=25000
            )
            balance = await db.scalar(
                select(func.sum(FinancialTransaction.amount))
                .select_from(FinancialTransaction)
                .where(FinancialTransaction.tenant_id == tenant)
            )
            assert int(balance or 0) == -25000

            today = datetime.now(UTC).date()
            metric = await shop.run("USER", ComputeMetric, day=today)
            with pytest.raises(ValueError, match="missing"):
                await shop.run("USER", FreezeBusinessSnapshot, day=today - timedelta(days=5))
            frozen = await shop.run("USER", FreezeBusinessSnapshot, day=today)
            other_snapshot_id = str(uuid4())
            db.add(
                WorkspaceRecord(
                    tenant_id=other.id,
                    kind="business_snapshots",
                    id=UUID(other_snapshot_id),
                    payload={
                        "snapshot_id": other_snapshot_id,
                        "day": "2020-01-01",
                        "cut_off": datetime.now(UTC).isoformat(),
                        "metrics": [
                            {"metric": "daily_fulfilled_revenue", "value": 0, "source_version": 1}
                        ],
                    },
                )
            )
            await db.flush()
            with pytest.raises(ForbiddenError):
                await shop.run(
                    "USER",
                    CompareSnapshots,
                    baseline_id=other_snapshot_id,
                    current_id=frozen["snapshot_id"],
                )
            execution_id = uuid4()
            metric_day = today - timedelta(days=1)
            metric = await shop.run("USER", ComputeMetric, day=metric_day)
            metric_id = metric["metric_id"]
            start = datetime.combine(metric_day, datetime.min.time(), tzinfo=UTC)
            db.add(
                WorkspaceRecord(
                    tenant_id=tenant,
                    kind="execution",
                    id=execution_id,
                    payload={
                        "status": "completed",
                        "completed_at": (start - timedelta(hours=1)).isoformat(),
                        "action_id": str(uuid4()),
                    },
                )
            )
            await db.flush()
            future = await shop.run("USER", ComputeMetric, day=today + timedelta(days=2))
            with pytest.raises(ValueError, match="closed observation window"):
                await shop.run(
                    "USER",
                    Evaluate,
                    execution_id=str(execution_id),
                    metric_id=future["metric_id"],
                    target=0,
                )
            outcome = await shop.run(
                "USER", Evaluate, execution_id=str(execution_id), metric_id=metric_id, target=0
            )
            with pytest.raises(ForbiddenError):
                await shop.run(
                    "USER",
                    RecordOutcomeFeedback,
                    outcome_id=str(uuid4()),
                    feedback="x",
                )
            open_outcome_id = uuid4()
            db.add(
                WorkspaceRecord(
                    tenant_id=tenant,
                    kind="outcome",
                    id=open_outcome_id,
                    payload={
                        "outcome_id": str(open_outcome_id),
                        "execution_id": str(execution_id),
                        "status": "completed",
                        "start": start.isoformat(),
                        "end": (start + timedelta(days=30)).isoformat(),
                    },
                )
            )
            await db.flush()
            with pytest.raises(ValueError, match="still open"):
                await shop.run(
                    "USER",
                    RecordOutcomeFeedback,
                    outcome_id=str(open_outcome_id),
                    feedback="x",
                )
            feedback = await shop.run(
                "USER", RecordOutcomeFeedback, outcome_id=outcome["outcome_id"], feedback="ok"
            )
            assert feedback["status"] == "recorded"
    finally:
        await engine.dispose()


async def test_growth_contact_duplicate_and_ambiguous_conversation_rejected() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            tenant = shop.tenant.id
            first = await shop.run("USER", RegisterCustomer, name="A", code="C-1")
            second = await shop.run("USER", RegisterCustomer, name="B", code="C-2")
            await shop.run(
                "USER",
                UpdateCustomerContact,
                customer_id=first["customer_id"],
                consent=True,
                expected_version=0,
                phone="+6281111",
            )
            with pytest.raises(ValueError, match="already used"):
                await shop.run(
                    "USER",
                    UpdateCustomerContact,
                    customer_id=second["customer_id"],
                    consent=True,
                    expected_version=0,
                    phone="+6281111",
                )
            await shop.run(
                "USER",
                UpdateCustomerContact,
                customer_id=second["customer_id"],
                consent=True,
                expected_version=0,
                phone="+6282222",
            )
            auto = await shop.run(
                "USER",
                LinkConversation,
                channel="whatsapp",
                counterparty_number="+6281111",
            )
            assert auto["customer_id"] == first["customer_id"]
            duplicate_contact_id = uuid4()
            db.add(
                WorkspaceRecord(
                    tenant_id=tenant,
                    kind="customer_contact",
                    id=duplicate_contact_id,
                    payload={
                        "customer_id": second["customer_id"],
                        "phone": "+6281111",
                        "version": 1,
                    },
                )
            )
            await db.flush()
            with pytest.raises(ValueError, match="multiple"):
                await shop.run(
                    "USER",
                    LinkConversation,
                    channel="whatsapp",
                    counterparty_number="+6281111",
                )
            linked = await shop.run(
                "USER",
                LinkConversation,
                channel="whatsapp",
                counterparty_number="+6281111",
                customer_id=first["customer_id"],
            )
            assert linked["customer_id"] == first["customer_id"]
            campaign = await shop.run(
                "USER",
                DraftCampaign,
                name="Promo",
                objective="reach",
                target_audience="all",
                budget_cap=100000,
                cost=50000,
            )
            with pytest.raises(ValueError, match="changed"):
                await shop.run(
                    "USER",
                    ApproveCampaign,
                    campaign_id=campaign["campaign_id"],
                    expected_version=99,
                    content_reviewed=True,
                )
            approved = await shop.run(
                "USER",
                ApproveCampaign,
                campaign_id=campaign["campaign_id"],
                expected_version=1,
                content_reviewed=True,
            )
            assert approved["status"] == "approved"
            with pytest.raises(ValueError, match="draft"):
                await shop.run(
                    "USER",
                    ApproveCampaign,
                    campaign_id=campaign["campaign_id"],
                    expected_version=2,
                    content_reviewed=True,
                )
    finally:
        await engine.dispose()
