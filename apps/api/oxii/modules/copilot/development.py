from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ReasoningProvider
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.billing import repository
from oxii.modules.billing.schemas import PlanEntitlement, PlanRevision
from oxii.modules.copilot.access import require_processing
from oxii.modules.orchestration.context import (
    AI_RUN_ACTION,
    AccountSnapshot,
    AgentExecutionContext,
    BusinessSnapshot,
    ExecutionPolicy,
    JobIdentity,
    SubscriptionSnapshot,
    UsageQuota,
    resolve_context,
)
from oxii.modules.orchestration.usage import Reservation, UsageOperation
from oxii.modules.workspace.operations import Context


@dataclass(frozen=True, slots=True)
class PlanGrant:
    feature_code: str
    limit: int | None
    window: str


def resolve_entitlement(
    revisions: Iterable[PlanRevision], plan_code: str, now: datetime
) -> PlanEntitlement:
    current = [
        revision
        for revision in revisions
        if revision.plan.code == plan_code
        and revision.plan.status == "ACTIVE"
        and revision.plan.effective_at <= now
    ]
    if not current:
        raise ForbiddenError()
    for entitlement in max(current, key=lambda revision: revision.version).plan.entitlements:
        if entitlement.feature_code == AI_RUN_ACTION and entitlement.enabled:
            return entitlement
    raise ForbiddenError()


def usage_window(now: datetime, reset_policy: str) -> str:
    utc_now = now.astimezone(UTC)
    if reset_policy == "MONTHLY":
        return f"{utc_now.year:04d}-{utc_now.month:02d}"
    return utc_now.date().isoformat()


def plan_grant(revisions: Iterable[PlanRevision], plan_code: str, now: datetime) -> PlanGrant:
    entitlement = resolve_entitlement(revisions, plan_code, now)
    return PlanGrant(
        feature_code=entitlement.feature_code,
        limit=int(entitlement.quota_limit) if entitlement.quota_limit is not None else None,
        window=usage_window(now, entitlement.reset_policy),
    )


@dataclass(frozen=True)
class DevelopmentMeter:
    factory: async_sessionmaker[AsyncSession]
    slug: str
    plan_code: str

    async def scope(self, db: AsyncSession, tenant: UUID, account: UUID) -> Context:
        await db.execute(select(func.set_config("app.tenant_id", str(tenant), True)))
        row = await db.scalar(
            select(User)
            .join(Tenant, User.tenant_id == Tenant.id)
            .where(
                Tenant.id == tenant,
                Tenant.slug == self.slug,
                Tenant.status == "active",
                User.id == account,
                User.role == "owner",
                User.status == "active",
                User.email_verified_at.is_not(None),
            )
            .with_for_update()
        )
        if row is None or not self.slug:
            raise ForbiddenError()
        now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
        return Context(db, Identity(account, tenant, row.email, row.role), now)

    async def grant(self, ctx: Context) -> PlanGrant:
        return plan_grant(await repository.catalog(ctx.db, ctx.now), self.plan_code, ctx.now)

    async def used(self, ctx: Context, window: str) -> int:
        return len(await ctx.find("development_ai_usage", period=window))

    def resolver(
        self, provider: ReasoningProvider
    ) -> Callable[[JobIdentity], Awaitable[AgentExecutionContext]]:
        async def resolve(job: JobIdentity) -> AgentExecutionContext:
            async with self.factory.begin() as db:
                ctx = await self.scope(db, job.tenant_id, job.user_id)
                await require_processing(ctx)
                grant = await self.grant(ctx)
                return await resolve_context(
                    provider=provider,
                    authenticated_user_id=job.user_id,
                    business_id=job.tenant_id,
                    job=job,
                    account=AccountSnapshot(job.user_id, "USER", "ACTIVE"),
                    business=BusinessSnapshot(job.tenant_id, job.tenant_id, job.user_id, self.slug),
                    subscription=SubscriptionSnapshot(job.tenant_id, "TRIALING"),
                    entitlements=[grant.feature_code],
                    quota=UsageQuota(await self.used(ctx, grant.window), grant.limit),
                    policy=ExecutionPolicy(frozenset({grant.feature_code})),
                    correlation_id=f"development:{job.job_id}",
                )

        return resolve

    async def reserve(self, operation: UsageOperation) -> Reservation:
        key = uuid5(operation.account_id, operation.operation_id)
        async with self.factory.begin() as db:
            ctx = await self.scope(db, operation.business_id, operation.account_id)
            await require_processing(ctx)
            grant = await self.grant(ctx)
            if await ctx.lookup("development_ai_usage", key):
                return Reservation(operation, key, "DUPLICATE")
            if operation.quantity != 1 or (
                grant.limit is not None and await self.used(ctx, grant.window) >= grant.limit
            ):
                return Reservation(operation, key, "REJECTED")
            await ctx.put(
                "development_ai_usage",
                key,
                {
                    "account": str(operation.account_id),
                    "day": ctx.now.date().isoformat(),
                    "period": grant.window,
                    "status": "RESERVED",
                    "operation": operation.operation_id,
                },
            )
            return Reservation(operation, key, "RESERVED")

    async def finish(
        self, reservation: Reservation, outcome: Literal["COMMITTED", "FAILED"]
    ) -> bool:
        operation = reservation.operation
        async with self.factory.begin() as db:
            ctx = await self.scope(db, operation.business_id, operation.account_id)
            row = await ctx.get("development_ai_usage", reservation.reservation_id)
            if (
                row["account"] != str(operation.account_id)
                or row["operation"] != operation.operation_id
            ):
                return False
            if row["status"] != "RESERVED":
                return bool(row["status"] == outcome)
            row["status"] = outcome
            await ctx.put("development_ai_usage", reservation.reservation_id, row)
            return True
