from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from oxii.infrastructure.llm.base import ReasoningOutput, ReasoningRequest
from oxii.modules.orchestration.consumer import (
    BUSINESS_STATUS_ACTIVE,
    AgentContextConsumer,
    EntitlementSnapshot,
    OwnedBusinessSnapshot,
)
from oxii.modules.orchestration.context import (
    ACCOUNT_STATUS_ACTIVE,
    AI_RUN_ACTION,
    ROLE_USER,
    AccountSnapshot,
    AgentExecutionContext,
    ContextErrorCode,
    ExecutionContextError,
    ExecutionPolicy,
    JobIdentity,
    SubscriptionSnapshot,
    UsageQuota,
)

AUTH_USER = uuid4()
OTHER_USER = uuid4()
BUSINESS_ID = uuid4()
TENANT = uuid4()
JOB_ID = uuid4()
NOW = datetime.now(UTC)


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


class FakeIdentityPort:
    def __init__(self, account: AccountSnapshot | None) -> None:
        self.account = account
        self.calls: list[UUID] = []

    async def account_snapshot(self, *, user_id: UUID) -> AccountSnapshot | None:
        self.calls.append(user_id)
        return self.account


class FakeBusinessPort:
    def __init__(self, record: OwnedBusinessSnapshot | None) -> None:
        self.record = record
        self.calls: list[tuple[UUID, UUID]] = []

    async def business_snapshot(
        self, *, owner_user_id: UUID, tenant_id: UUID
    ) -> OwnedBusinessSnapshot | None:
        self.calls.append((owner_user_id, tenant_id))
        return self.record


class FakeEntitlementPort:
    def __init__(self, snapshot: EntitlementSnapshot | None) -> None:
        self.snapshot = snapshot
        self.calls: list[UUID] = []

    async def entitlement_snapshot(self, *, business_id: UUID) -> EntitlementSnapshot | None:
        self.calls.append(business_id)
        return self.snapshot


def make_job(**changes: object) -> JobIdentity:
    return dataclasses.replace(
        JobIdentity(job_id=JOB_ID, user_id=AUTH_USER, tenant_id=TENANT), **changes
    )


def make_account(**changes: object) -> AccountSnapshot:
    return dataclasses.replace(
        AccountSnapshot(user_id=AUTH_USER, role=ROLE_USER, status=ACCOUNT_STATUS_ACTIVE),
        **changes,
    )


def make_business(**changes: object) -> OwnedBusinessSnapshot:
    return dataclasses.replace(
        OwnedBusinessSnapshot(
            business_id=BUSINESS_ID,
            tenant_id=TENANT,
            owner_user_id=AUTH_USER,
            business_slug="verified",
            status=BUSINESS_STATUS_ACTIVE,
        ),
        **changes,
    )


def make_entitlements(**changes: object) -> EntitlementSnapshot:
    return dataclasses.replace(
        EntitlementSnapshot(
            subscription=SubscriptionSnapshot(business_id=BUSINESS_ID, status="ACTIVE"),
            feature_codes=frozenset({AI_RUN_ACTION, "jobs.read"}),
            quota=UsageQuota(used=3, limit=10),
        ),
        **changes,
    )


def make_policy(**changes: object) -> ExecutionPolicy:
    return dataclasses.replace(
        ExecutionPolicy(allowed_actions=frozenset({AI_RUN_ACTION, "jobs.read"})), **changes
    )


class _Unset:
    pass


_UNSET = _Unset()


class Harness:
    def __init__(
        self,
        *,
        provider: SpyProvider | _Unset | None = _UNSET,
        account: AccountSnapshot | _Unset | None = _UNSET,
        business: OwnedBusinessSnapshot | _Unset | None = _UNSET,
        entitlements: EntitlementSnapshot | _Unset | None = _UNSET,
        policy: ExecutionPolicy | _Unset = _UNSET,
    ) -> None:
        self.provider: SpyProvider | None = (
            provider if provider is None or isinstance(provider, SpyProvider) else SpyProvider()
        )
        account_value = (
            account if account is None or isinstance(account, AccountSnapshot) else make_account()
        )
        business_value = (
            business
            if business is None or isinstance(business, OwnedBusinessSnapshot)
            else make_business()
        )
        entitlement_value = (
            entitlements
            if entitlements is None or isinstance(entitlements, EntitlementSnapshot)
            else make_entitlements()
        )
        policy_value = policy if isinstance(policy, ExecutionPolicy) else make_policy()
        self.identity = FakeIdentityPort(account_value)
        self.business_port = FakeBusinessPort(business_value)
        self.entitlement_port = FakeEntitlementPort(entitlement_value)
        self.consumer = AgentContextConsumer(
            provider=self.provider,
            identity=self.identity,
            business=self.business_port,
            entitlements=self.entitlement_port,
            policy=policy_value,
            clock=lambda: NOW,
        )


@pytest.mark.unit
async def test_consumer_resolves_verified_context_from_job_identity() -> None:
    harness = Harness()
    job = make_job()
    ctx = await harness.consumer.resolve(job)
    assert isinstance(ctx, AgentExecutionContext)
    assert ctx.job_id == JOB_ID
    assert ctx.authenticated_user_id == AUTH_USER
    assert ctx.business_id == BUSINESS_ID
    assert ctx.tenant_id == TENANT
    assert ctx.business_slug == "verified"
    assert ctx.account_status == ACCOUNT_STATUS_ACTIVE
    assert ctx.subscription_status == "ACTIVE"
    assert AI_RUN_ACTION in ctx.entitlements
    assert isinstance(ctx.entitlements, frozenset)
    assert ctx.quota_remaining == 7
    assert ctx.policy.allows(AI_RUN_ACTION)
    assert ctx.correlation_id == f"job:{JOB_ID}"
    assert ctx.approval_reference is None
    assert ctx.provider.wraps(harness.provider)
    request = ReasoningRequest(task="t", intent="general", selected_agent="business_reasoner")
    output = await ctx.provider.generate_structured(request)
    assert output.summary == "ok"
    assert harness.provider.requests == [request]


@pytest.mark.unit
async def test_consumer_is_callable_matching_job_service_resolver_signature() -> None:
    harness = Harness()
    resolver: Callable[[JobIdentity], Awaitable[AgentExecutionContext]] = harness.consumer
    job = make_job()
    ctx = await resolver(job)
    assert ctx.job_id == job.job_id
    resolve_params = list(inspect.signature(AgentContextConsumer.resolve).parameters)
    assert resolve_params == ["self", "job"]


@pytest.mark.unit
async def test_ports_receive_only_server_derived_identifiers() -> None:
    harness = Harness()
    job = make_job()
    await harness.consumer.resolve(job)
    assert harness.identity.calls == [job.user_id]
    assert harness.business_port.calls == [(job.user_id, job.tenant_id)]
    assert harness.entitlement_port.calls == [BUSINESS_ID]


@pytest.mark.unit
async def test_correlation_id_is_derived_from_the_job_not_the_client() -> None:
    harness = Harness()
    first = await harness.consumer.resolve(make_job(job_id=uuid4()))
    second = await harness.consumer.resolve(make_job(job_id=uuid4()))
    assert first.correlation_id.startswith("job:")
    assert second.correlation_id.startswith("job:")
    assert first.correlation_id != second.correlation_id


@pytest.mark.unit
async def test_worker_revalidation_fetches_fresh_snapshots_on_every_call() -> None:
    harness = Harness()
    job = make_job()
    first = await harness.consumer.resolve(job)
    second = await harness.consumer.resolve(job)
    shared = dataclasses.fields(AgentExecutionContext)
    for field in shared:
        if field.name == "provider":
            assert first.provider.wraps(harness.provider)
            assert second.provider.wraps(harness.provider)
        else:
            assert getattr(first, field.name) == getattr(second, field.name)
    assert len(harness.identity.calls) == 2
    assert len(harness.business_port.calls) == 2
    assert len(harness.entitlement_port.calls) == 2


@pytest.mark.unit
async def test_unlimited_quota_is_allowed() -> None:
    harness = Harness(entitlements=make_entitlements(quota=UsageQuota(used=999, limit=None)))
    ctx = await harness.consumer.resolve(make_job())
    assert ctx.quota_remaining is None


@pytest.mark.unit
async def test_valid_subscription_states_are_accepted() -> None:
    for status in ("TRIALING", "ACTIVE", "GRACE_PERIOD"):
        snapshot = make_entitlements(
            subscription=SubscriptionSnapshot(business_id=BUSINESS_ID, status=status)
        )
        harness = Harness(entitlements=snapshot)
        ctx = await harness.consumer.resolve(make_job())
        assert ctx.subscription_status == status


REJECTIONS: list[tuple[dict[str, object], ContextErrorCode]] = [
    ({"provider": None}, ContextErrorCode.PROVIDER_UNAVAILABLE),
    ({"account": None}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": None}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(status="PROVISIONING")}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(status="SUSPENDED")}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(status="CLOSED")}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(tenant_id=uuid4())}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(owner_user_id=OTHER_USER)}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"business": make_business(business_id=uuid4())}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"account": make_account(user_id=OTHER_USER)}, ContextErrorCode.IDENTITY_MISMATCH),
    ({"account": make_account(role="ADMIN")}, ContextErrorCode.ROLE_NOT_USER),
    ({"account": make_account(role="member")}, ContextErrorCode.ROLE_NOT_USER),
    ({"account": make_account(status="SUSPENDED")}, ContextErrorCode.ACCOUNT_INACTIVE),
    ({"account": make_account(status="DEACTIVATED")}, ContextErrorCode.ACCOUNT_INACTIVE),
    (
        {"entitlements": None},
        ContextErrorCode.PROVIDER_UNAVAILABLE,
    ),
    (
        {
            "entitlements": make_entitlements(
                subscription=SubscriptionSnapshot(business_id=uuid4(), status="ACTIVE")
            )
        },
        ContextErrorCode.IDENTITY_MISMATCH,
    ),
    (
        {
            "entitlements": make_entitlements(
                subscription=SubscriptionSnapshot(business_id=BUSINESS_ID, status="EXPIRED")
            )
        },
        ContextErrorCode.SUBSCRIPTION_INVALID,
    ),
    (
        {
            "entitlements": make_entitlements(
                subscription=SubscriptionSnapshot(business_id=BUSINESS_ID, status="CANCELED")
            )
        },
        ContextErrorCode.SUBSCRIPTION_INVALID,
    ),
    (
        {"entitlements": make_entitlements(feature_codes=frozenset({"jobs.read"}))},
        ContextErrorCode.ENTITLEMENT_MISSING,
    ),
    (
        {"entitlements": make_entitlements(feature_codes=frozenset())},
        ContextErrorCode.ENTITLEMENT_MISSING,
    ),
    (
        {"entitlements": make_entitlements(quota=UsageQuota(used=10, limit=10))},
        ContextErrorCode.QUOTA_EXHAUSTED,
    ),
    (
        {"entitlements": make_entitlements(quota=UsageQuota(used=-1, limit=10))},
        ContextErrorCode.QUOTA_EXHAUSTED,
    ),
    (
        {"policy": make_policy(allowed_actions=frozenset({"jobs.read"}))},
        ContextErrorCode.POLICY_DISALLOWED,
    ),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    REJECTIONS,
    ids=[f"{i}-{code.value}" for i, (_, code) in enumerate(REJECTIONS)],
)
async def test_consumer_fails_closed_before_any_model_call(
    overrides: dict[str, object], expected_code: ContextErrorCode
) -> None:
    provider = SpyProvider()
    kwargs: dict[str, object] = {"provider": provider}
    kwargs.update(overrides)
    harness = Harness(**kwargs)  # type: ignore[arg-type]
    with pytest.raises(ExecutionContextError) as exc_info:
        await harness.consumer.resolve(make_job())
    assert exc_info.value.code == expected_code
    assert provider.requests == []
    if harness.provider is not None:
        assert harness.provider.requests == []


@pytest.mark.unit
async def test_no_mock_provider_fallback_when_real_provider_missing() -> None:
    harness = Harness(provider=None)
    assert harness.provider is None
    with pytest.raises(ExecutionContextError) as exc_info:
        await harness.consumer.resolve(make_job())
    assert exc_info.value.code == ContextErrorCode.PROVIDER_UNAVAILABLE
