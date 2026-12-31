from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ReasoningProvider
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.copilot.access import require_processing
from oxii.modules.orchestration.context import (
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


@dataclass(frozen=True)
class DevelopmentMeter:
    factory: async_sessionmaker[AsyncSession]
    slug: str
    daily_limit: int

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
        if row is None or not self.slug or self.daily_limit <= 0:
            raise ForbiddenError()
        now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
        return Context(db, Identity(account, tenant, row.email, row.role), now)

    async def used(self, ctx: Context) -> int:
        return len(await ctx.find("development_ai_usage", day=ctx.now.date().isoformat()))

    def resolver(
        self, provider: ReasoningProvider
    ) -> Callable[[JobIdentity], Awaitable[AgentExecutionContext]]:
        async def resolve(job: JobIdentity) -> AgentExecutionContext:
            async with self.factory.begin() as db:
                ctx = await self.scope(db, job.tenant_id, job.user_id)
                await require_processing(ctx)
                return await resolve_context(
                    provider=provider,
                    authenticated_user_id=job.user_id,
                    business_id=job.tenant_id,
                    job=job,
                    account=AccountSnapshot(job.user_id, "USER", "ACTIVE"),
                    business=BusinessSnapshot(job.tenant_id, job.tenant_id, job.user_id, self.slug),
                    subscription=SubscriptionSnapshot(job.tenant_id, "TRIALING"),
                    entitlements=["ai.run"],
                    quota=UsageQuota(await self.used(ctx), self.daily_limit),
                    policy=ExecutionPolicy(frozenset({"ai.run"})),
                    correlation_id=f"development:{job.job_id}",
                )

        return resolve

    async def reserve(self, operation: UsageOperation) -> Reservation:
        key = uuid5(operation.account_id, operation.operation_id)
        async with self.factory.begin() as db:
            ctx = await self.scope(db, operation.business_id, operation.account_id)
            await require_processing(ctx)
            if await ctx.lookup("development_ai_usage", key):
                return Reservation(operation, key, "DUPLICATE")
            if operation.quantity != 1 or await self.used(ctx) >= self.daily_limit:
                return Reservation(operation, key, "REJECTED")
            await ctx.put(
                "development_ai_usage",
                key,
                {
                    "account": str(operation.account_id),
                    "day": ctx.now.date().isoformat(),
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
