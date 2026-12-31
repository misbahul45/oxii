"""Typed PM consumer resolving a persisted JobIdentity into a verified AgentExecutionContext."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from oxii.infrastructure.llm.base import ReasoningProvider
from oxii.modules.orchestration.context import (
    AccountSnapshot,
    AgentExecutionContext,
    BusinessSnapshot,
    ContextErrorCode,
    ExecutionContextError,
    ExecutionPolicy,
    JobIdentity,
    SubscriptionSnapshot,
    UsageQuota,
    resolve_context,
)

BUSINESS_STATUS_ACTIVE = "ACTIVE"


@dataclass(frozen=True, slots=True)
class OwnedBusinessSnapshot:
    business_id: UUID
    tenant_id: UUID
    owner_user_id: UUID
    business_slug: str
    status: str


@dataclass(frozen=True, slots=True)
class EntitlementSnapshot:
    subscription: SubscriptionSnapshot
    feature_codes: frozenset[str]
    quota: UsageQuota


class IdentitySnapshotPort(Protocol):
    async def account_snapshot(self, *, user_id: UUID) -> AccountSnapshot | None: ...


class BusinessSnapshotPort(Protocol):
    async def business_snapshot(
        self, *, owner_user_id: UUID, tenant_id: UUID
    ) -> OwnedBusinessSnapshot | None: ...


class EntitlementSnapshotPort(Protocol):
    async def entitlement_snapshot(self, *, business_id: UUID) -> EntitlementSnapshot | None: ...


def job_correlation_id(job: JobIdentity) -> str:
    return f"job:{job.job_id}"


class AgentContextConsumer:
    def __init__(
        self,
        *,
        provider: ReasoningProvider | None,
        identity: IdentitySnapshotPort,
        business: BusinessSnapshotPort,
        entitlements: EntitlementSnapshotPort,
        policy: ExecutionPolicy,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._provider = provider
        self._identity = identity
        self._business = business
        self._entitlements = entitlements
        self._policy = policy
        self._clock = clock

    async def resolve(self, job: JobIdentity) -> AgentExecutionContext:
        account = await self._identity.account_snapshot(user_id=job.user_id)
        if account is None:
            raise ExecutionContextError(
                ContextErrorCode.IDENTITY_MISMATCH,
                "No account snapshot for the job user; failing closed",
            )
        owned = await self._business.business_snapshot(
            owner_user_id=job.user_id, tenant_id=job.tenant_id
        )
        if owned is None:
            raise ExecutionContextError(
                ContextErrorCode.IDENTITY_MISMATCH,
                "No business owned by the job user is bound to the job tenant",
            )
        if owned.status != BUSINESS_STATUS_ACTIVE:
            raise ExecutionContextError(
                ContextErrorCode.IDENTITY_MISMATCH,
                "Business is not active and cannot execute agents",
            )
        business = BusinessSnapshot(
            business_id=owned.business_id,
            tenant_id=owned.tenant_id,
            owner_user_id=owned.owner_user_id,
            business_slug=owned.business_slug,
        )
        entitlement = await self._entitlements.entitlement_snapshot(
            business_id=business.business_id
        )
        if entitlement is None:
            raise ExecutionContextError(
                ContextErrorCode.PROVIDER_UNAVAILABLE,
                "Entitlement provider unavailable; failing closed",
            )
        now = self._clock() if self._clock is not None else None
        return await resolve_context(
            provider=self._provider,
            authenticated_user_id=job.user_id,
            business_id=business.business_id,
            job=job,
            account=account,
            business=business,
            subscription=entitlement.subscription,
            entitlements=entitlement.feature_codes,
            quota=entitlement.quota,
            policy=self._policy,
            correlation_id=job_correlation_id(job),
            now=now,
        )

    def __call__(self, job: JobIdentity) -> Awaitable[AgentExecutionContext]:
        return self.resolve(job)
