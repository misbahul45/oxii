from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from uuid import UUID

from oxii.infrastructure.llm.base import (
    ReasoningOutput,
    ReasoningProvider,
    ReasoningRequest,
)

AI_RUN_ACTION = "ai.run"
ROLE_USER = "USER"
ACCOUNT_STATUS_ACTIVE = "ACTIVE"
APPROVAL_TTL = timedelta(hours=24)
VALID_SUBSCRIPTION_STATUSES = frozenset({"TRIALING", "ACTIVE", "GRACE_PERIOD"})


class ContextErrorCode(StrEnum):
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    CORRELATION_MISSING = "CORRELATION_MISSING"
    IDENTITY_MISMATCH = "IDENTITY_MISMATCH"
    ROLE_NOT_USER = "ROLE_NOT_USER"
    ACCOUNT_INACTIVE = "ACCOUNT_INACTIVE"
    SUBSCRIPTION_INVALID = "SUBSCRIPTION_INVALID"
    ENTITLEMENT_MISSING = "ENTITLEMENT_MISSING"
    QUOTA_EXHAUSTED = "QUOTA_EXHAUSTED"
    POLICY_DISALLOWED = "POLICY_DISALLOWED"
    APPROVAL_INVALID = "APPROVAL_INVALID"
    SELF_APPROVAL_NOT_ALLOWED = "SELF_APPROVAL_NOT_ALLOWED"


class ExecutionContextError(Exception):
    def __init__(self, code: ContextErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class JobIdentity:
    job_id: UUID
    user_id: UUID
    tenant_id: UUID


@dataclass(frozen=True, slots=True)
class AccountSnapshot:
    user_id: UUID
    role: str
    status: str


@dataclass(frozen=True, slots=True)
class BusinessSnapshot:
    business_id: UUID
    tenant_id: UUID
    owner_user_id: UUID
    business_slug: str


@dataclass(frozen=True, slots=True)
class SubscriptionSnapshot:
    business_id: UUID
    status: str


@dataclass(frozen=True, slots=True)
class UsageQuota:
    used: int
    limit: int | None

    @property
    def exhausted(self) -> bool:
        return self.limit is not None and self.used >= self.limit

    @property
    def remaining(self) -> int | None:
        if self.limit is None:
            return None
        return max(0, self.limit - self.used)


@dataclass(frozen=True, slots=True)
class ExecutionPolicy:
    allowed_actions: frozenset[str]

    def allows(self, action: str) -> bool:
        return action in self.allowed_actions


@dataclass(frozen=True, slots=True)
class ApprovalReference:
    approval_id: UUID
    job_id: UUID
    business_id: UUID
    proposed_by: UUID
    approved_by: UUID
    approved_at: datetime


class TrustedReasoningProvider(ReasoningProvider):
    def __init__(self, provider: ReasoningProvider | None) -> None:
        self._provider = provider

    def wraps(self, provider: ReasoningProvider) -> bool:
        return self._require() is provider

    def _require(self) -> ReasoningProvider:
        if self._provider is None:
            raise ExecutionContextError(
                ContextErrorCode.PROVIDER_UNAVAILABLE,
                "No trusted reasoning provider is configured; failing closed",
            )
        return self._provider

    @property
    def name(self) -> str:
        return self._require().name

    @property
    def model(self) -> str:
        return self._require().model

    @property
    def is_mock(self) -> bool:
        return self._require().is_mock

    async def generate_structured(self, request: ReasoningRequest) -> ReasoningOutput:
        return await self._require().generate_structured(request)


@dataclass(frozen=True, slots=True)
class AgentExecutionContext:
    business_slug: str
    authenticated_user_id: UUID
    business_id: UUID
    tenant_id: UUID
    job_id: UUID
    account_status: str
    subscription_status: str
    entitlements: frozenset[str]
    quota_remaining: int | None
    policy: ExecutionPolicy
    correlation_id: str
    approval_reference: ApprovalReference | None
    provider: TrustedReasoningProvider


def _validate_approval(
    approval: ApprovalReference,
    *,
    job: JobIdentity,
    business: BusinessSnapshot,
    authenticated_user_id: UUID,
    now: datetime,
) -> None:
    if approval.job_id != job.job_id or approval.business_id != business.business_id:
        raise ExecutionContextError(
            ContextErrorCode.APPROVAL_INVALID,
            "Approval is not bound to this job and business",
        )
    if approval.approved_by != authenticated_user_id:
        raise ExecutionContextError(
            ContextErrorCode.APPROVAL_INVALID,
            "Approval must be confirmed directly by the authenticated USER",
        )
    if approval.proposed_by == approval.approved_by:
        raise ExecutionContextError(
            ContextErrorCode.SELF_APPROVAL_NOT_ALLOWED,
            "An agent cannot approve its own action",
        )
    if approval.approved_at.utcoffset() is None or now.utcoffset() is None:
        raise ExecutionContextError(
            ContextErrorCode.APPROVAL_INVALID,
            "Approval timestamps must be timezone-aware",
        )
    age = now - approval.approved_at
    if age < timedelta(0) or age >= APPROVAL_TTL:
        raise ExecutionContextError(
            ContextErrorCode.APPROVAL_INVALID,
            "Approval is outside its 24 hour validity window",
        )


async def resolve_context(
    *,
    provider: ReasoningProvider | None,
    authenticated_user_id: UUID,
    business_id: UUID,
    job: JobIdentity,
    account: AccountSnapshot,
    business: BusinessSnapshot,
    subscription: SubscriptionSnapshot,
    entitlements: Iterable[str],
    quota: UsageQuota,
    policy: ExecutionPolicy,
    correlation_id: str,
    approval_reference: ApprovalReference | None = None,
    now: datetime | None = None,
) -> AgentExecutionContext:
    if provider is None:
        raise ExecutionContextError(
            ContextErrorCode.PROVIDER_UNAVAILABLE,
            "No trusted reasoning provider is configured; failing closed",
        )
    correlation = correlation_id.strip()
    if not correlation:
        raise ExecutionContextError(
            ContextErrorCode.CORRELATION_MISSING,
            "A correlation id is required for agent execution",
        )
    if (
        account.user_id != authenticated_user_id
        or job.user_id != authenticated_user_id
        or not business.business_slug.strip()
        or business.business_id != business_id
        or subscription.business_id != business_id
        or business.owner_user_id != authenticated_user_id
        or business.tenant_id != job.tenant_id
    ):
        raise ExecutionContextError(
            ContextErrorCode.IDENTITY_MISMATCH,
            "Authenticated identity does not match the job user or business tenant",
        )
    if account.role != ROLE_USER:
        raise ExecutionContextError(
            ContextErrorCode.ROLE_NOT_USER,
            "Agent execution requires the USER role",
        )
    if account.status != ACCOUNT_STATUS_ACTIVE:
        raise ExecutionContextError(
            ContextErrorCode.ACCOUNT_INACTIVE,
            "Agent execution requires an active account",
        )
    if subscription.status not in VALID_SUBSCRIPTION_STATUSES:
        raise ExecutionContextError(
            ContextErrorCode.SUBSCRIPTION_INVALID,
            "Subscription does not allow agent execution",
        )
    effective_entitlements = frozenset(entitlements)
    if AI_RUN_ACTION not in effective_entitlements:
        raise ExecutionContextError(
            ContextErrorCode.ENTITLEMENT_MISSING,
            "The ai.run entitlement is required for agent execution",
        )
    if quota.used < 0 or quota.exhausted:
        raise ExecutionContextError(
            ContextErrorCode.QUOTA_EXHAUSTED,
            "AI quota is exhausted for this business",
        )
    if not policy.allows(AI_RUN_ACTION):
        raise ExecutionContextError(
            ContextErrorCode.POLICY_DISALLOWED,
            "Execution policy disallows ai.run",
        )
    resolved_now = now if now is not None else datetime.now(UTC)
    if approval_reference is not None:
        _validate_approval(
            approval_reference,
            job=job,
            business=business,
            authenticated_user_id=authenticated_user_id,
            now=resolved_now,
        )
    return AgentExecutionContext(
        business_slug=business.business_slug,
        authenticated_user_id=authenticated_user_id,
        business_id=business_id,
        tenant_id=job.tenant_id,
        job_id=job.job_id,
        account_status=account.status,
        subscription_status=subscription.status,
        entitlements=effective_entitlements,
        quota_remaining=quota.remaining,
        policy=policy,
        correlation_id=correlation,
        approval_reference=approval_reference,
        provider=TrustedReasoningProvider(provider),
    )
