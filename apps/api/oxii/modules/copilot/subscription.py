from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ReasoningProvider
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.billing import repository
from oxii.modules.billing.schemas import Plan
from oxii.modules.billing.service import metering_window
from oxii.modules.copilot.access import require_processing
from oxii.modules.orchestration.context import (
    AI_RUN_ACTION,
    VALID_SUBSCRIPTION_STATUSES,
    AccountSnapshot,
    AgentExecutionContext,
    BusinessSnapshot,
    ExecutionPolicy,
    JobIdentity,
    SubscriptionSnapshot,
    UsageQuota,
    resolve_context,
)
from oxii.modules.workspace.operations import Context
from oxii.modules.workspaces.models import BusinessOwnership


async def ai_rights(ctx: Context) -> tuple[str, list[str], UsageQuota]:
    db = ctx.db
    await require_processing(ctx)
    now = ctx.now
    rights = await repository.rights_subscription(db, ctx.actor.tenant_id, now)
    if rights is None:
        raise ForbiddenError()
    revision = await repository.plan_revision(db, rights.plan_id, rights.plan_version)
    plan = Plan.model_validate(revision.snapshot)
    entitlements = [item.feature_code for item in plan.entitlements if item.enabled]
    grant = next(
        (item for item in plan.entitlements if item.feature_code == AI_RUN_ACTION and item.enabled),
        None,
    )
    if grant is None:
        raise ForbiddenError()
    if grant.metric_code is None:
        quota = UsageQuota(0, None)
    else:
        window = metering_window(grant, rights.period_start, rights.period_end, now)
        if window is None:
            raise ForbiddenError()
        used = await repository.usage_total(db, ctx.actor.tenant_id, grant.metric_code, window[0])
        quota = UsageQuota(used, int(grant.quota_limit) if grant.quota_limit else None)
    return rights.status, entitlements, quota


async def require_embedding_access(ctx: Context) -> None:
    status, _, quota = await ai_rights(ctx)
    if status not in VALID_SUBSCRIPTION_STATUSES or quota.exhausted:
        raise ForbiddenError()


@dataclass(frozen=True)
class ScopedBusiness:
    ctx: Context
    slug: str
    role: str


@dataclass(frozen=True)
class SubscriptionMeter:
    factory: async_sessionmaker[AsyncSession]

    async def scope(self, db: AsyncSession, tenant: UUID, account: UUID) -> ScopedBusiness:
        await db.execute(select(func.set_config("app.tenant_id", str(tenant), True)))
        row = (
            await db.execute(
                select(User, Tenant.slug)
                .join(Tenant, User.tenant_id == Tenant.id)
                .where(
                    Tenant.id == tenant,
                    Tenant.status == "active",
                    User.id == account,
                    User.tenant_id == tenant,
                    User.status == "active",
                    User.email_verified_at.is_not(None),
                )
            )
        ).first()
        if row is None:
            raise ForbiddenError()
        user, slug = row
        ownership = await db.scalar(
            select(BusinessOwnership).where(
                BusinessOwnership.tenant_id == tenant,
                BusinessOwnership.owner_user_id == account,
                BusinessOwnership.ownership_status == "verified",
            )
        )
        if ownership is None:
            raise ForbiddenError()
        now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
        return ScopedBusiness(
            Context(db, Identity(account, tenant, user.email, user.role), now), slug, user.role
        )

    def resolver(
        self, provider: ReasoningProvider
    ) -> Callable[[JobIdentity], Awaitable[AgentExecutionContext]]:
        async def resolve(job: JobIdentity) -> AgentExecutionContext:
            async with self.factory.begin() as db:
                scoped = await self.scope(db, job.tenant_id, job.user_id)
                ctx = scoped.ctx
                status, entitlements, quota = await ai_rights(ctx)
                return await resolve_context(
                    provider=provider,
                    authenticated_user_id=job.user_id,
                    business_id=job.tenant_id,
                    job=job,
                    account=AccountSnapshot(job.user_id, scoped.role, "ACTIVE"),
                    business=BusinessSnapshot(
                        job.tenant_id, job.tenant_id, job.user_id, scoped.slug
                    ),
                    subscription=SubscriptionSnapshot(job.tenant_id, status),
                    entitlements=entitlements,
                    quota=quota,
                    policy=ExecutionPolicy(frozenset(entitlements)),
                    correlation_id=f"subscription:{job.job_id}",
                )

        return resolve
