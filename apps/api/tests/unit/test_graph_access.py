from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from oxii.infrastructure.llm.mock import MockReasoningProvider
from oxii.modules.orchestration.graph import build_graph, initial_state
from oxii.modules.orchestration.usage import Reservation


def meter(status: str = "RESERVED") -> AsyncMock:
    usage = AsyncMock()
    usage.reserve.side_effect = lambda operation: Reservation(operation, uuid4(), status)
    usage.finish.return_value = True
    return usage


@pytest.mark.unit
async def test_real_provider_is_never_called_without_verified_business_context() -> None:
    provider = AsyncMock()
    provider.is_mock = False
    provider.name = "external"
    state = initial_state(
        job_id=str(uuid4()),
        tenant_id=str(uuid4()),
        user_id=str(uuid4()),
        thread_id="untrusted",
        task="Show sales",
    )
    state["business_context"] = {"account_role": "USER", "effective_entitlements": ["ai.run"]}
    result = await build_graph(provider=provider).ainvoke(state)
    provider.generate_structured.assert_not_awaited()
    assert result["errors"][0]["code"] == "BUSINESS_CONTEXT_DENIED"
    assert result["result"]["status"] == "failed"


@pytest.mark.unit
async def test_explicit_mock_remains_identifiable() -> None:
    state = initial_state(
        job_id=str(uuid4()),
        tenant_id=str(uuid4()),
        user_id=str(uuid4()),
        thread_id="demo",
        task="Show sales",
    )
    result = await build_graph(provider=MockReasoningProvider()).ainvoke(state)
    assert result["result"]["is_mock"] is True


@pytest.mark.unit
@pytest.mark.parametrize("foreign", [False, True, "provider"])
async def test_resolver_must_match_the_job_before_reasoning(foreign: bool | str) -> None:
    from oxii.modules.orchestration.context import resolve_context
    from tests.unit.test_agent_context import SpyProvider, make_job, resolve_kwargs

    provider = SpyProvider()
    job = make_job()
    state = initial_state(
        job_id=str(uuid4() if foreign is True else job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="verified",
        task="Show sales",
    )
    trusted = SpyProvider() if foreign == "provider" else provider
    context = await resolve_context(**resolve_kwargs(provider=trusted))
    resolver = AsyncMock(return_value=context)
    result = await build_graph(provider=provider, resolve=resolver, usage=meter()).ainvoke(state)
    if foreign:
        assert provider.requests == []
        assert result["errors"][0]["code"] == "BUSINESS_CONTEXT_DENIED"
    else:
        assert result["evaluation"]["status"] == "completed"
        assert provider.requests[0].business_context["business_id"] == str(context.business_id)


@pytest.mark.unit
async def test_retry_budget_cannot_be_extended_by_negative_input() -> None:
    from oxii.infrastructure.llm.base import ProviderError

    provider = AsyncMock()
    provider.name = "mock"
    provider.is_mock = True
    provider.generate_structured.side_effect = ProviderError("OFFLINE", "Unavailable")
    state = initial_state(
        job_id=str(uuid4()),
        tenant_id=str(uuid4()),
        user_id=str(uuid4()),
        thread_id="retry",
        task="Show sales",
        max_iterations=2,
    )
    state["iteration_count"] = -3
    result = await build_graph(provider=provider).ainvoke(state)
    assert result["evaluation"]["status"] == "failed"
    assert provider.generate_structured.await_count == 2


@pytest.mark.unit
async def test_job_service_resolves_identity_from_persisted_job() -> None:
    from unittest.mock import MagicMock, patch

    from oxii.modules.jobs.service import JobService
    from oxii.modules.orchestration.context import resolve_context
    from tests.unit.test_agent_context import SpyProvider, make_job, resolve_kwargs

    provider = SpyProvider()
    expected = make_job()
    job = MagicMock(id=expected.job_id, tenant_id=expected.tenant_id, user_id=expected.user_id)
    job.task = "Show sales"
    resolver = AsyncMock(return_value=await resolve_context(**resolve_kwargs(provider=provider)))
    checkpoints = MagicMock()
    checkpoints.session.return_value.__aenter__.return_value = None
    service = JobService(
        settings=MagicMock(job_max_attempts=2, job_timeout_seconds=10),
        session_factory=MagicMock(),
        redis=MagicMock(),
        dispatcher=MagicMock(),
        provider=provider,
        checkpointer_factory=checkpoints,
        resolve_agent_context=resolver,
        usage=meter(),
    )
    with patch("oxii.modules.jobs.service.DatabaseEventRecorder", return_value=AsyncMock()):
        result, code, _ = await service._run_graph(job, "lease")
    assert resolver.await_count == 2
    resolver.assert_awaited_with(expected)
    assert result is not None and code is None
    assert len(provider.requests) == 1


@pytest.mark.unit
@pytest.mark.parametrize("status", ["RESERVED", "DUPLICATE", "REJECTED", "OFFLINE", "UNSET"])
async def test_usage_required_before_external_call(status: str) -> None:
    from oxii.modules.orchestration.context import resolve_context
    from tests.unit.test_agent_context import SpyProvider, make_job, resolve_kwargs

    provider = SpyProvider()
    job = make_job()
    state = initial_state(
        job_id=str(job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="usage",
        task="Show sales",
    )
    context = await resolve_context(**resolve_kwargs(provider=provider))
    resolver = AsyncMock(return_value=context)
    usage = meter(status)
    if status == "OFFLINE":
        usage.reserve.side_effect = TimeoutError
    result = await build_graph(
        provider=provider, resolve=resolver, usage=None if status == "UNSET" else usage
    ).ainvoke(state)
    assert len(provider.requests) == int(status == "RESERVED")
    assert usage.reserve.await_count == int(status != "UNSET")
    if status == "RESERVED":
        operation = usage.reserve.await_args.args[0]
        assert operation.operation_id == f"job:{job.job_id}:ai.run:1"
        assert operation.business_id == context.business_id
        assert usage.finish.await_args.args[1] == "COMMITTED"
        assert result["evaluation"]["status"] == "completed"
    else:
        usage.finish.assert_not_awaited()
        assert result["evaluation"]["status"] == "failed"


@pytest.mark.unit
@pytest.mark.parametrize("failure", ["finalize", "model", "scope"])
async def test_meter_failures_never_replay_uncertain_effects(failure: str) -> None:
    from dataclasses import replace

    from oxii.infrastructure.llm.base import ProviderError
    from oxii.modules.orchestration.context import resolve_context
    from oxii.modules.orchestration.usage import UsageDenied, metered_call
    from tests.unit.test_agent_context import resolve_kwargs

    context = await resolve_context(**resolve_kwargs())
    usage = meter()
    invoke = AsyncMock()
    if failure == "scope":
        usage.reserve.side_effect = lambda op: Reservation(
            replace(op, business_id=uuid4()), uuid4(), "RESERVED"
        )
    elif failure == "model":
        invoke.side_effect = ProviderError("OFFLINE", "offline")
    else:
        usage.finish.return_value = False
    with pytest.raises(ProviderError if failure == "model" else UsageDenied):
        await metered_call(usage, context, 1, invoke)
    assert invoke.await_count == int(failure != "scope")
    if failure == "scope":
        usage.finish.assert_not_awaited()
    else:
        assert usage.finish.await_args.args[1] == ("FAILED" if failure == "model" else "COMMITTED")


@pytest.mark.unit
async def test_suspension_reason_reaches_job_without_reserving() -> None:
    from oxii.modules.orchestration.context import ContextErrorCode, ExecutionContextError
    from tests.unit.test_agent_context import SpyProvider, make_job

    job = make_job()
    state = initial_state(
        job_id=str(job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="suspended",
        task="Show sales",
    )
    resolver = AsyncMock(side_effect=ExecutionContextError(ContextErrorCode.ACCOUNT_INACTIVE, "x"))
    usage = meter()
    result = await build_graph(provider=SpyProvider(), resolve=resolver, usage=usage).ainvoke(state)
    usage.reserve.assert_not_awaited()
    assert result["errors"][0]["code"] == "ACCOUNT_INACTIVE"
    assert "Akun" in result["errors"][0]["message"]


@pytest.mark.unit
async def test_resolver_forbidden_is_terminal_and_sanitized() -> None:
    from oxii.core.errors import ForbiddenError
    from tests.unit.test_agent_context import SpyProvider, make_job

    job = make_job()
    provider = SpyProvider()
    resolver = AsyncMock(side_effect=ForbiddenError("sensitive resolver detail"))
    usage = meter()
    state = initial_state(
        job_id=str(job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="forbidden",
        task="Show sales",
    )
    result = await build_graph(provider=provider, resolve=resolver, usage=usage).ainvoke(state)
    error = result["errors"][0]
    assert error["code"] == "BUSINESS_CONTEXT_DENIED"
    assert error["terminal"] is True
    assert "sensitive resolver detail" not in error["message"]
    assert result["result"]["status"] == "failed"
    assert result["iteration_count"] == 0
    assert resolver.await_count == 1
    assert provider.requests == []
    usage.reserve.assert_not_awaited()


@pytest.mark.unit
async def test_resolver_forbidden_on_recheck_stops_before_model_or_retry() -> None:
    from oxii.core.errors import ForbiddenError
    from oxii.modules.orchestration.context import resolve_context
    from oxii.modules.orchestration.usage import can_retry_job
    from tests.unit.test_agent_context import SpyProvider, make_job, resolve_kwargs

    provider = SpyProvider()
    job = make_job()
    context = await resolve_context(**resolve_kwargs(provider=provider))
    calls = 0

    async def resolve(identity):
        nonlocal calls
        calls += 1
        assert identity == job
        if calls > 1:
            raise ForbiddenError("sensitive recheck detail")
        return context

    usage = meter()
    state = initial_state(
        job_id=str(job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="forbidden-recheck",
        task="Show sales",
        max_iterations=3,
    )
    result = await build_graph(provider=provider, resolve=resolve, usage=usage).ainvoke(state)
    error = result["errors"][0]
    assert error["code"] == "BUSINESS_CONTEXT_DENIED"
    assert error["terminal"] is True
    assert not can_retry_job(error["code"])
    assert "sensitive recheck detail" not in str(result)
    assert result["iteration_count"] == 1
    assert calls == 2
    assert provider.requests == []
    usage.reserve.assert_not_awaited()


@pytest.mark.unit
@pytest.mark.parametrize(
    "code",
    ["ACCOUNT_INACTIVE", "QUOTA_EXHAUSTED", "USAGE_RECONCILIATION_REQUIRED", "USAGE_DUPLICATE"],
)
def test_terminal_denials_do_not_schedule_new_job_deliveries(code: str) -> None:
    from oxii.modules.orchestration.usage import can_retry_job

    assert not can_retry_job(code)
    assert can_retry_job("NETWORK_TIMEOUT")
