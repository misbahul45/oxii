import asyncio
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.modules.billing.models import PlanRecord
from oxii.modules.billing.schemas import Plan, PlanEntitlement, PlanPrice


def initial_plans(now: datetime) -> list[Plan]:
    return [
        Plan(
            plan_id=UUID(f"30000000-0000-4000-8000-{number:012d}"),
            code=name.upper(),
            name=name,
            description=f"{name} monthly plan",
            price=PlanPrice(amount=amount, currency="IDR"),
            billing_interval="MONTHLY",
            trial_duration_days=14 if name == "Trial" else 0,
            status="ACTIVE",
            effective_at=now,
            entitlements=[
                PlanEntitlement(
                    feature_code="ai.run",
                    metric_code="AI_REQUEST",
                    enabled=True,
                    quota_limit=limit,
                    reset_policy="MONTHLY",
                )
            ],
        )
        for number, (name, amount, limit) in enumerate(
            [
                ("Trial", "0", "50"),
                ("Starter", "100000", "500"),
                ("Professional", "250000", "2500"),
                ("Business", "500000", "10000"),
            ],
            start=1,
        )
    ]


async def seed_plans(factory: async_sessionmaker[AsyncSession]) -> None:
    now = datetime.now(UTC)
    async with factory.begin() as session:
        for plan in initial_plans(now):
            await session.execute(
                insert(PlanRecord)
                .values(
                    plan_id=plan.plan_id,
                    version=1,
                    recorded_at=now,
                    effective_at=now,
                    reason="Initial development catalog",
                    request_id="development-seed",
                    snapshot=plan.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["plan_id", "version"])
            )


async def main() -> None:
    settings = get_settings()
    if settings.app_env.value not in {"development", "test"} or make_url(
        settings.database_url
    ).host not in {"localhost", "postgres", "127.0.0.1"}:
        raise RuntimeError("The sample catalog requires a local development or test database")
    engine = create_engine(settings)
    try:
        await seed_plans(create_session_factory(engine))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
