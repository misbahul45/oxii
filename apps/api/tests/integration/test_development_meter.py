from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.billing.models import PlanRecord
from oxii.modules.billing.schemas import Plan, PlanEntitlement, PlanPrice
from oxii.modules.copilot.development import DevelopmentMeter
from oxii.modules.orchestration.usage import UsageOperation
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


def metered_plan(now: datetime) -> Plan:
    return Plan(
        plan_id=uuid4(),
        code=f"METER{uuid4().hex[:8]}",
        name="Meter test plan",
        description="Development meter integration plan",
        price=PlanPrice(amount="0", currency="IDR"),
        billing_interval="MONTHLY",
        trial_duration_days=0,
        status="ACTIVE",
        effective_at=now,
        entitlements=[
            PlanEntitlement(
                feature_code="ai.run",
                metric_code="AI_REQUEST",
                enabled=True,
                quota_limit="1",
                reset_policy="MONTHLY",
            )
        ],
    )


async def test_real_development_usage_is_scoped_plan_bounded_and_idempotent() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            owner = await shop.actor("owner")
            member = await shop.actor("member")
            now = datetime.now(UTC) - timedelta(seconds=1)
            plan = metered_plan(now)
            await db.execute(
                pg_insert(PlanRecord)
                .values(
                    plan_id=plan.plan_id,
                    version=1,
                    recorded_at=now,
                    effective_at=now,
                    reason="Meter integration test catalog",
                    request_id=str(uuid4()),
                    snapshot=plan.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["plan_id", "version"])
            )
            await db.flush()
            factory = async_sessionmaker(
                await db.connection(),
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            meter = DevelopmentMeter(factory, shop.tenant.slug, plan.code)
            operation = UsageOperation(owner.tenant_id, owner.user_id, "chat:test", "test")
            with pytest.raises(ForbiddenError):
                await DevelopmentMeter(factory, "other", plan.code).reserve(operation)
            with pytest.raises(ForbiddenError):
                await meter.reserve(UsageOperation(owner.tenant_id, member.user_id, "a", "a"))
            with pytest.raises(ForbiddenError):
                await DevelopmentMeter(factory, shop.tenant.slug, "MISSING").reserve(operation)
            first = await meter.reserve(operation)
            assert first.status == "RESERVED"
            assert (await meter.reserve(operation)).status == "DUPLICATE"
            assert await meter.finish(first, "COMMITTED")
            assert not await meter.finish(first, "FAILED")
            second = UsageOperation(owner.tenant_id, owner.user_id, str(uuid4()), "test")
            assert (await meter.reserve(second)).status == "REJECTED"
    finally:
        await engine.dispose()
