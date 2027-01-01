from datetime import UTC, datetime, time, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.modules.accounts.models import Tenant
from oxii.modules.analytics.metrics import ComputeMetric, metric_snapshot_id
from oxii.modules.foundation.models import (
    Customer,
    FinancialAccount,
    FinancialTransaction,
    Order,
    OrderItem,
    Product,
    ProductPrice,
    PurchaseOrder,
    PurchaseOrderItem,
    StockBalance,
    Supplier,
)
from oxii.modules.insights.analytics import ComparePeriods
from oxii.modules.insights.command_center import SaveSummaryPeriod, SelectSummaryPeriod
from oxii.modules.insights.digital_twin import CompareSnapshots, FreezeBusinessSnapshot
from oxii.modules.insights.finance import PostExpense, RecordIncome
from oxii.modules.insights.outcome import RecordOutcomeFeedback
from oxii.modules.insights.overview import read_insights
from oxii.modules.insights.sandbox import CompareScenarios, SimulatePriceChange
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import ConfigureWorkspace, Context, open_context, perform
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def _ctx(db: AsyncSession, actor, slug: str) -> Context:
    return await open_context(db, actor, slug)


async def seed_business(db: AsyncSession, tenant_id) -> SimpleNamespace:
    account = FinancialAccount(tenant_id=tenant_id, code="CASH", name="Cash drawer")
    product = Product(tenant_id=tenant_id, sku="COF", name="Coffee")
    supplier = Supplier(tenant_id=tenant_id, code="SUP", name="Supplier Co")
    customer = Customer(tenant_id=tenant_id, code="CUS", name="Walk-in")
    db.add_all([account, product, supplier, customer])
    await db.flush()
    now = datetime.now(UTC)
    db.add(
        ProductPrice(
            tenant_id=tenant_id,
            product_id=product.id,
            amount=18000,
            effective_at=now - timedelta(days=3),
        )
    )
    po = PurchaseOrder(tenant_id=tenant_id, supplier_id=supplier.id, reference="PO-1")
    db.add(po)
    await db.flush()
    db.add(
        PurchaseOrderItem(
            tenant_id=tenant_id,
            purchase_order_id=po.id,
            product_id=product.id,
            quantity=10,
            unit_price=12000,
        )
    )
    day = (now - timedelta(days=1)).date()
    prev_day = day - timedelta(days=1)
    order = Order(
        tenant_id=tenant_id,
        customer_id=customer.id,
        reference="ORD-1",
        status="fulfilled",
        fulfilled_at=datetime.combine(day, time(12), tzinfo=UTC),
    )
    prev_order = Order(
        tenant_id=tenant_id,
        customer_id=customer.id,
        reference="ORD-0",
        status="fulfilled",
        fulfilled_at=datetime.combine(prev_day, time(12), tzinfo=UTC),
    )
    cancelled = Order(
        tenant_id=tenant_id,
        customer_id=customer.id,
        reference="ORD-X",
        status="cancelled",
    )
    db.add_all([order, prev_order, cancelled])
    await db.flush()
    db.add(
        OrderItem(
            tenant_id=tenant_id,
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            unit_price=25000,
        )
    )
    db.add(
        OrderItem(
            tenant_id=tenant_id,
            order_id=prev_order.id,
            product_id=product.id,
            quantity=1,
            unit_price=10000,
        )
    )
    db.add(StockBalance(tenant_id=tenant_id, product_id=product.id, quantity=7, reserved=1))
    await db.flush()
    return SimpleNamespace(
        account=account,
        product=product,
        day=day,
        prev_day=prev_day,
        now=now,
    )


async def test_insights_business_flow_end_to_end() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            user = await shop.provision_user()
            slug = shop.tenant.slug
            tenant = shop.tenant.id
            seeded = await seed_business(db, tenant)
            await db.flush()

            settings = await shop.run("USER", ConfigureWorkspace, timezone="UTC")
            assert settings["timezone"] == "UTC"

            key = str(uuid4())
            expense = await shop.run(
                "USER",
                PostExpense,
                key=key,
                account_id=seeded.account.id,
                reference="EXP-1",
                amount=25000,
            )
            assert expense["status"] == "posted"
            assert expense["amount"] == -25000
            assert expense["balance_after"] == -25000
            assert (
                await shop.run(
                    "USER",
                    PostExpense,
                    key=key,
                    account_id=seeded.account.id,
                    reference="EXP-1",
                    amount=25000,
                )
                == expense
            )
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(FinancialTransaction)
                    .where(
                        FinancialTransaction.tenant_id == tenant,
                        FinancialTransaction.reference == "EXP-1",
                    )
                )
            ) == 1
            with pytest.raises(ValueError, match="already posted"):
                await shop.run(
                    "USER",
                    PostExpense,
                    account_id=seeded.account.id,
                    reference="EXP-1",
                    amount=25000,
                )
            with pytest.raises(IdempotencyConflictError):
                await shop.run(
                    "USER",
                    PostExpense,
                    key=key,
                    account_id=seeded.account.id,
                    reference="EXP-1",
                    amount=1000,
                )

            income = await shop.run(
                "USER",
                RecordIncome,
                account_id=seeded.account.id,
                reference="INC-1",
                amount=50000,
                currency="IDR",
                effective_at=seeded.day,
                category="sales",
            )
            assert income["status"] == "recorded"
            assert income["amount"] == 50000
            assert income["effective_at"] == seeded.day.isoformat()
            assert income["category"] == "sales"
            with pytest.raises(ValueError, match="Currency"):
                await shop.run(
                    "USER",
                    RecordIncome,
                    account_id=seeded.account.id,
                    reference="INC-2",
                    amount=1000,
                    currency="USD",
                    effective_at=seeded.day,
                    category="sales",
                )

            metric = await shop.run("USER", ComputeMetric, day=seeded.day)
            prev_metric = await shop.run("USER", ComputeMetric, day=seeded.prev_day)
            assert metric["value"] == 25000
            assert prev_metric["value"] == 10000

            card = await shop.run(
                "USER",
                SelectSummaryPeriod,
                period_start=seeded.prev_day,
                period_end=seeded.day + timedelta(days=1),
            )
            assert card["status"] == "visible"
            assert card["value"] == 35000
            assert card["source"] == "metric_snapshots"
            assert card["period_start"] == seeded.prev_day.isoformat()
            assert card["period_end"] == (seeded.day + timedelta(days=1)).isoformat()
            with pytest.raises(ValueError, match="reversed"):
                await shop.run(
                    "USER",
                    SelectSummaryPeriod,
                    period_start=seeded.day + timedelta(days=1),
                    period_end=seeded.prev_day,
                )

            saved = await shop.run(
                "USER",
                SaveSummaryPeriod,
                period_start=seeded.prev_day,
                period_end=seeded.day + timedelta(days=1),
            )
            assert saved["status"] == "saved"
            assert saved["timezone"] == "UTC"
            assert saved["metric"] == metric["metric"]
            assert saved["source"] == "metric_snapshots"
            assert saved["value"] == 35000
            with pytest.raises(ValueError, match="incomplete"):
                await shop.run(
                    "USER",
                    SaveSummaryPeriod,
                    period_start=seeded.prev_day,
                    period_end=seeded.day + timedelta(days=2),
                )

            comparison = await shop.run(
                "USER",
                ComparePeriods,
                baseline_start=seeded.prev_day,
                baseline_end=seeded.day,
                current_start=seeded.day,
                current_end=seeded.day + timedelta(days=1),
            )
            assert comparison["status"] == "compared"
            assert comparison["baseline"]["value"] == 10000
            assert comparison["current"]["value"] == 25000
            assert comparison["change"] == 15000
            assert comparison["timezone"] == "UTC"
            with pytest.raises(ValueError, match="not comparable"):
                await shop.run(
                    "USER",
                    ComparePeriods,
                    baseline_start=seeded.prev_day,
                    baseline_end=seeded.day,
                    current_start=seeded.day,
                    current_end=seeded.day + timedelta(days=2),
                )

            frozen = await shop.run("USER", FreezeBusinessSnapshot, day=seeded.day)
            assert frozen["status"] == "frozen"
            assert frozen["metrics"][0]["metric_id"] == str(metric_snapshot_id(tenant, seeded.day))
            assert frozen["metrics"][0]["source_version"] == metric["source_version"]
            assert frozen["cash_position"] == 25000
            assert frozen["stock"] == [
                {"product_id": str(seeded.product.id), "quantity": 7, "reserved": 1}
            ]
            prev_frozen = await shop.run("USER", FreezeBusinessSnapshot, day=seeded.prev_day)
            snap_cmp = await shop.run(
                "USER",
                CompareSnapshots,
                baseline_id=prev_frozen["snapshot_id"],
                current_id=frozen["snapshot_id"],
            )
            assert snap_cmp["status"] == "compared"
            assert snap_cmp["deltas"][0]["delta"] == 15000

            scenario = await shop.run("USER", SimulatePriceChange, product_id=seeded.product.id)
            assert scenario["status"] == "simulated"
            assert scenario["baseline"] == {"price": 18000, "cost": 12000, "margin": 6000}
            assert scenario["projected"]["price"] == 19800
            assert scenario["margin_delta"] == 1800
            prices = await db.scalars(
                select(ProductPrice.amount).where(ProductPrice.tenant_id == tenant)
            )
            assert list(prices) == [18000]
            scenario20 = await shop.run(
                "USER", SimulatePriceChange, product_id=seeded.product.id, price_change_percent=20
            )
            scn_cmp = await shop.run(
                "USER",
                CompareScenarios,
                scenario_ids=[scenario["scenario_id"], scenario20["scenario_id"]],
            )
            assert scn_cmp["status"] == "compared"
            assert len(scn_cmp["scenarios"]) == 2

            start = datetime.combine(seeded.day, time.min, tzinfo=UTC)
            execution_id = uuid4()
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
            outcome = await shop.run(
                "USER",
                Evaluate,
                execution_id=execution_id,
                metric_id=metric["metric_id"],
                target=20000,
            )
            assert outcome["status"] == "completed"
            assert outcome["delta"] == 5000
            assert outcome["start"] == start.isoformat()
            feedback = await shop.run(
                "USER",
                RecordOutcomeFeedback,
                outcome_id=outcome["outcome_id"],
                feedback="Price cut worked",
            )
            assert feedback["status"] == "recorded"
            assert feedback["outcome_id"] == outcome["outcome_id"]
            assert feedback["execution_id"] == outcome["execution_id"]

            ctx = await _ctx(db, user, slug)
            data = await read_insights(ctx, slug)
            assert data["workspace"]["slug"] == slug
            assert data["setup"]["required"] is False
            assert data["accounts"][0]["code"] == "CASH"
            assert data["accounts"][0]["balance"] == 25000
            assert {t["reference"] for t in data["transactions"]} == {"EXP-1", "INC-1"}
            assert {o["reference"] for o in data["orders"]} == {"ORD-0", "ORD-1", "ORD-X"}
            assert data["products"][0]["sku"] == "COF"
            assert len(data["metrics"]) == 2
            assert len(data["snapshots"]) == 2
            assert len(data["scenarios"]) == 2
            assert len(data["outcomes"]) == 1
            assert len(data["feedback"]) == 1
            assert len(data["cards"]) == 1
            assert data["summary_period"]["status"] == "saved"
    finally:
        await engine.dispose()


async def test_insights_commands_require_verified_owner_and_tenant_lock() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await db.flush()
            seeded = await seed_business(db, shop.tenant.id)
            await db.flush()
            now = datetime.now(UTC)

            stranger_tenant = Tenant(name="Other", slug=str(uuid4()))
            db.add(stranger_tenant)
            await db.flush()
            from oxii.core.security import Identity
            from oxii.modules.accounts.models import User
            from oxii.modules.auth.models import AuthSession

            stranger_user = User(
                tenant_id=stranger_tenant.id,
                email=f"{uuid4()}@example.test",
                role="USER",
                password_hash="unused",
                email_verified_at=now,
            )
            db.add(stranger_user)
            await db.flush()
            stranger_session = AuthSession(
                user_id=stranger_user.id,
                tenant_id=stranger_tenant.id,
                expires_at=now + timedelta(hours=1),
            )
            db.add(stranger_session)
            await db.flush()
            db.add(
                WorkspaceMembership(
                    tenant_id=stranger_tenant.id, user_id=stranger_user.id, role="USER"
                )
            )
            await BusinessOwnershipRepository().create_ownership(
                db, tenant_id=stranger_tenant.id, owner_user_id=stranger_user.id
            )
            await db.flush()
            stranger = Identity(
                stranger_user.id,
                stranger_tenant.id,
                stranger_user.email,
                "USER",
                "session",
                stranger_session.id,
            )
            with pytest.raises(ForbiddenError):
                await perform(
                    db,
                    stranger,
                    PostExpense(
                        workspace_slug=shop.tenant.slug,
                        account_id=seeded.account.id,
                        reference="EXP-9",
                        amount=100,
                    ),
                    str(uuid4()),
                )

            unowned_user = User(
                tenant_id=shop.tenant.id,
                email=f"{uuid4()}@example.test",
                role="USER",
                password_hash="unused",
                email_verified_at=now,
            )
            db.add(unowned_user)
            await db.flush()
            unowned_session = AuthSession(
                user_id=unowned_user.id,
                tenant_id=shop.tenant.id,
                expires_at=now + timedelta(hours=1),
            )
            db.add(unowned_session)
            db.add(
                WorkspaceMembership(tenant_id=shop.tenant.id, user_id=unowned_user.id, role="USER")
            )
            await db.flush()
            unowned = Identity(
                unowned_user.id,
                shop.tenant.id,
                unowned_user.email,
                "USER",
                "session",
                unowned_session.id,
            )
            with pytest.raises(ForbiddenError):
                await perform(
                    db,
                    unowned,
                    PostExpense(
                        workspace_slug=shop.tenant.slug,
                        account_id=seeded.account.id,
                        reference="EXP-8",
                        amount=100,
                    ),
                    str(uuid4()),
                )

            member = await shop.actor("member")
            with pytest.raises(ForbiddenError):
                await perform(
                    db,
                    member,
                    PostExpense(
                        workspace_slug=shop.tenant.slug,
                        account_id=seeded.account.id,
                        reference="EXP-7",
                        amount=100,
                    ),
                    str(uuid4()),
                )

            admin = await shop.actor("ADMIN")
            with pytest.raises(ForbiddenError):
                await perform(
                    db,
                    admin,
                    PostExpense(
                        workspace_slug=shop.tenant.slug,
                        account_id=seeded.account.id,
                        reference="EXP-6",
                        amount=100,
                    ),
                    str(uuid4()),
                )

            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(FinancialTransaction)
                    .where(FinancialTransaction.tenant_id == shop.tenant.id)
                )
            ) == 0
    finally:
        await engine.dispose()


async def test_insights_overview_flags_first_use_setup_for_empty_business() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            user = await shop.provision_user()
            ctx = await _ctx(db, user, shop.tenant.slug)
            data = await read_insights(ctx, shop.tenant.slug)
            assert data["setup"]["required"] is True
            assert "configure_timezone" in data["setup"]["missing"]
            assert "create_financial_account" in data["setup"]["missing"]
            assert "register_product" in data["setup"]["missing"]
            assert data["accounts"] == []
            assert data["transactions"] == []
            assert data["orders"] == []
            assert data["snapshots"] == []
    finally:
        await engine.dispose()
