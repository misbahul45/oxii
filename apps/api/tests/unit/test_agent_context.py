from __future__ import annotations

import dataclasses
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from oxii.infrastructure.llm.base import (
    ReasoningOutput,
    ReasoningRequest,
)
from oxii.modules.orchestration.context import (
    ACCOUNT_STATUS_ACTIVE,
    AI_RUN_ACTION,
    ROLE_USER,
    AccountSnapshot,
    AgentExecutionContext,
    ApprovalReference,
    BusinessSnapshot,
    ContextErrorCode,
    ExecutionContextError,
    ExecutionPolicy,
    JobIdentity,
    SubscriptionSnapshot,
    TrustedReasoningProvider,
    UsageQuota,
    resolve_context,
)

AUTH_USER = uuid4()
OTHER_USER = uuid4()
BUSINESS_ID = uuid4()
TENANT = uuid4()
JOB_ID = uuid4()
NOW = datetime.now(UTC)
CORRELATION = "corr-ctx-001"


class SpyProvider:
    def __init__(self) -> None:
        self.requests: list[ReasoningRequest] = []

    @property
    def name(self) -> str:
        return "spy"

    @property
    def model(self) -> str:
        return "spy-v1"

    @property
    def is_mock(self) -> bool:
        return False

    async def generate_structured(self, request: ReasoningRequest) -> ReasoningOutput:
        self.requests.append(request)
        return ReasoningOutput(
            summary="ok",
            key_points=["point"],
            recommended_actions=["action"],
            confidence=0.9,
            provider=self.name,
            model=self.model,
            is_mock=False,
        )


def make_job(**changes: object) -> JobIdentity:
    return dataclasses.replace(
        JobIdentity(job_id=JOB_ID, user_id=AUTH_USER, tenant_id=TENANT), **changes
    )


def make_account(**changes: object) -> AccountSnapshot:
    return dataclasses.replace(
        AccountSnapshot(user_id=AUTH_USER, role=ROLE_USER, status=ACCOUNT_STATUS_ACTIVE),
        **changes,
    )


def make_business(**changes: object) -> BusinessSnapshot:
    return dataclasses.replace(
        BusinessSnapshot(
            business_id=BUSINESS_ID,
            tenant_id=TENANT,
            owner_user_id=AUTH_USER,
            business_slug="verified",
        ),
        **changes,
    )


def make_subscription(**changes: object) -> SubscriptionSnapshot:
    return dataclasses.replace(
        SubscriptionSnapshot(business_id=BUSINESS_ID, status="ACTIVE"), **changes
    )


def make_policy(**changes: object) -> ExecutionPolicy:
    return dataclasses.replace(
        ExecutionPolicy(allowed_actions=frozenset({AI_RUN_ACTION, "jobs.read"})), **changes
    )


def make_approval(**changes: object) -> ApprovalReference:
    return dataclasses.replace(
        ApprovalReference(
            approval_id=uuid4(),
            job_id=JOB_ID,
            business_id=BUSINESS_ID,
            proposed_by=uuid4(),
            approved_by=AUTH_USER,
            approved_at=NOW,
        ),
        **changes,
    )


def resolve_kwargs(**overrides: object) -> dict[str, object]:
    kwargs: dict[str, object] = {
        "provider": SpyProvider(),
        "authenticated_user_id": AUTH_USER,
        "business_id": BUSINESS_ID,
        "job": make_job(),
        "account": make_account(),
        "business": make_business(),
        "subscription": make_subscription(),
        "entitlements": {AI_RUN_ACTION, "jobs.read"},
        "quota": UsageQuota(used=3, limit=10),
        "policy": make_policy(),
        "correlation_id": CORRELATION,
        "approval_reference": None,
    }
    kwargs.update(overrides)
    return kwargs


async def test_resolve_context_returns_immutable_verified_context() -> None:
    provider = SpyProvider()
    approval = make_approval()
    ctx = await resolve_context(
        **resolve_kwargs(provider=provider, approval_reference=approval, now=NOW)
    )
    assert isinstance(ctx, AgentExecutionContext)
    assert ctx.authenticated_user_id == AUTH_USER
    assert ctx.business_id == BUSINESS_ID
    assert ctx.tenant_id == TENANT
    assert ctx.job_id == JOB_ID
    assert ctx.account_status == ACCOUNT_STATUS_ACTIVE
    assert ctx.subscription_status == "ACTIVE"
    assert isinstance(ctx.entitlements, frozenset)
    assert AI_RUN_ACTION in ctx.entitlements
    assert ctx.quota_remaining == 7
    assert ctx.policy.allows(AI_RUN_ACTION)
    assert ctx.correlation_id == CORRELATION
    assert ctx.approval_reference == approval
    assert isinstance(ctx.provider, TrustedReasoningProvider)
    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.correlation_id = "tampered"
    request = ReasoningRequest(
        task="analyze sales", intent="sales", selected_agent="business_reasoner"
    )
    output = await ctx.provider.generate_structured(request)
    assert output.summary == "ok"
    assert provider.requests == [request]


async def test_resolve_context_accepts_valid_subscription_states() -> None:
    for status in ("TRIALING", "ACTIVE", "GRACE_PERIOD"):
        ctx = await resolve_context(
            **resolve_kwargs(subscription=make_subscription(status=status), now=NOW)
        )
        assert ctx.subscription_status == status


async def test_resolve_context_allows_unlimited_quota() -> None:
    ctx = await resolve_context(**resolve_kwargs(quota=UsageQuota(used=999, limit=None), now=NOW))
    assert ctx.quota_remaining is None


async def test_trusted_provider_adapter_fails_closed_without_provider() -> None:
    adapter = TrustedReasoningProvider(None)
    with pytest.raises(ExecutionContextError) as name_exc:
        _ = adapter.name
    assert name_exc.value.code == ContextErrorCode.PROVIDER_UNAVAILABLE
    with pytest.raises(ExecutionContextError) as model_exc:
        _ = adapter.model
    assert model_exc.value.code == ContextErrorCode.PROVIDER_UNAVAILABLE
    with pytest.raises(ExecutionContextError) as mock_exc:
        _ = adapter.is_mock
    assert mock_exc.value.code == ContextErrorCode.PROVIDER_UNAVAILABLE
    with pytest.raises(ExecutionContextError) as call_exc:
        await adapter.generate_structured(
            ReasoningRequest(task="t", intent="general", selected_agent="business_reasoner")
        )
    assert call_exc.value.code == ContextErrorCode.PROVIDER_UNAVAILABLE


async def test_trusted_provider_adapter_delegates_to_inner_provider() -> None:
    inner = SpyProvider()
    adapter = TrustedReasoningProvider(inner)
    assert adapter.name == "spy"
    assert adapter.model == "spy-v1"
    assert adapter.is_mock is False
    request = ReasoningRequest(task="t", intent="general", selected_agent="business_reasoner")
    output = await adapter.generate_structured(request)
    assert output.provider == "spy"
    assert inner.requests == [request]


REJECTIONS: list[tuple[dict[str, object], ContextErrorCode]] = [
    ({"provider": None}, ContextErrorCode.PROVIDER_UNAVAILABLE),
    ({"correlation_id": ""}, ContextErrorCode.CORRELATION_MISSING),
    ({"correlation_id": "   "}, ContextErrorCode.CORRELATION_MISSING),
    ({"job": make_job(user_id=OTHER_USER)}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business_id": uuid4()}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(business_id=uuid4())}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(owner_user_id=OTHER_USER)}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(tenant_id=uuid4())}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"account": make_account(user_id=OTHER_USER)}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"account": make_account(role="ADMIN")}, ContextErrorCode.ROLE_NOT_USER),
    ({"account": make_account(role="owner")}, ContextErrorCode.ROLE_NOT_USER),
    ({"account": make_account(role="member")}, ContextErrorCode.ROLE_NOT_USER),
    ({"account": make_account(status="suspended")}, ContextErrorCode.ACCOUNT_INACTIVE),
    ({"account": make_account(status="pending_deletion")}, ContextErrorCode.ACCOUNT_INACTIVE),
    ({"subscription": make_subscription(status="canceled")}, ContextErrorCode.SUBSCRIPTION_INVALID),
    ({"subscription": make_subscription(status="expired")}, ContextErrorCode.SUBSCRIPTION_INVALID),
    ({"subscription": make_subscription(status="past_due")}, ContextErrorCode.SUBSCRIPTION_INVALID),
    ({"entitlements": {"jobs.read"}}, ContextErrorCode.ENTITLEMENT_MISSING),
    ({"entitlements": set()}, ContextErrorCode.ENTITLEMENT_MISSING),
    ({"subscription": make_subscription(business_id=uuid4())}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"quota": UsageQuota(used=-1, limit=10)}, ContextErrorCode.QUOTA_EXHAUSTED),
    ({"quota": UsageQuota(used=10, limit=10)}, ContextErrorCode.QUOTA_EXHAUSTED),
    ({"quota": UsageQuota(used=42, limit=10)}, ContextErrorCode.QUOTA_EXHAUSTED),
    (
        {"policy": make_policy(allowed_actions=frozenset({"jobs.read"}))},
        ContextErrorCode.POLICY_DISALLOWED,
    ),
    (
        {"approval_reference": make_approval(proposed_by=AUTH_USER)},
        ContextErrorCode.SELF_APPROVAL_NOT_ALLOWED,
    ),
    (
        {"approval_reference": make_approval(approved_by=OTHER_USER)},
        ContextErrorCode.APPROVAL_INVALID,
    ),
    ({"approval_reference": make_approval(job_id=uuid4())}, ContextErrorCode.APPROVAL_INVALID),
    ({"approval_reference": make_approval(business_id=uuid4())}, ContextErrorCode.APPROVAL_INVALID),
    (
        {"approval_reference": make_approval(approved_at=NOW - timedelta(hours=25))},
        ContextErrorCode.APPROVAL_INVALID,
    ),
    (
        {"approval_reference": make_approval(approved_at=NOW + timedelta(hours=1))},
        ContextErrorCode.APPROVAL_INVALID,
    ),
    (
        {"approval_reference": make_approval(approved_at=NOW.replace(tzinfo=None))},
        ContextErrorCode.APPROVAL_INVALID,
    ),
]


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    REJECTIONS,
    ids=[f"{i}-{code.value}" for i, (_, code) in enumerate(REJECTIONS)],
)
async def test_resolve_context_fails_closed_before_model_call(
    overrides: dict[str, object], expected_code: ContextErrorCode
) -> None:
    provider = SpyProvider()
    kwargs = resolve_kwargs(provider=provider, now=NOW)
    kwargs.update(overrides)
    with pytest.raises(ExecutionContextError) as exc_info:
        await resolve_context(**kwargs)
    assert exc_info.value.code == expected_code
    assert provider.requests == []


async def test_approval_expires_at_ttl_boundary() -> None:
    approval = make_approval(approved_at=NOW - timedelta(hours=24))
    with pytest.raises(ExecutionContextError, match="validity window"):
        await resolve_context(**resolve_kwargs(approval_reference=approval, now=NOW))


async def test_resolve_context_without_approval_reference() -> None:
    ctx = await resolve_context(**resolve_kwargs(now=NOW))
    assert ctx.approval_reference is None
