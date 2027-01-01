from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.billing import repository
from oxii.modules.billing.models import PlanRecord
from oxii.modules.billing.schemas import Plan, PlanEntitlement, PlanRevision
from oxii.modules.billing.seed import initial_plans
from oxii.modules.copilot.development import (
    DevelopmentMeter,
    plan_grant,
    resolve_entitlement,
    usage_window,
)
from oxii.modules.orchestration.context import JobIdentity
from oxii.modules.orchestration.usage import UsageOperation

pytestmark = pytest.mark.unit

NOW = datetime(2027, 1, 15, 9, 30, tzinfo=UTC)
ACCOUNT = uuid4()
BUSINESS = uuid4()


def ai_run(
    *,
    enabled: bool = True,
    quota_limit: str | None = "50",
    reset_policy: str = "MONTHLY",
) -> PlanEntitlement:
    return PlanEntitlement(
        feature_code="ai.run",
        metric_code="AI_REQUEST",
        enabled=enabled,
        quota_limit=quota_limit,
        reset_policy=reset_policy,
    )


def plan(
    *,
    code: str = "TRIAL",
    status: str = "ACTIVE",
    entitlements: list[PlanEntitlement] | None = None,
) -> Plan:
    base = initial_plans(NOW)[0]
    return base.model_copy(
        update={
            "code": code,
            "status": status,
            "entitlements": [ai_run()] if entitlements is None else entitlements,
        }
    )


def revision(item: Plan, version: int = 1, *, effective_at: datetime | None = None) -> PlanRevision:
    effective = effective_at or item.effective_at
    return repository.revision(
        PlanRecord(
            plan_id=item.plan_id,
            version=version,
            recorded_at=NOW,
            effective_at=effective,
            actor_account_id=None,
            reason="Unit test revision",
            request_id="unit-test",
            key_hash=None,
            request_hash=None,
            snapshot=item.model_copy(update={"effective_at": effective}).model_dump(mode="json"),
        )
    )


def test_resolution_uses_latest_active_effective_revision() -> None:
    older = revision(plan(entitlements=[ai_run(quota_limit="50")]), version=1)
    newer = revision(plan(entitlements=[ai_run(quota_limit="80")]), version=2)
    scheduled = revision(
        plan(entitlements=[ai_run(quota_limit="999")]),
        version=3,
        effective_at=NOW + timedelta(days=1),
    )
    starter = revision(initial_plans(NOW)[1])
    entitlement = resolve_entitlement([older, starter, newer, scheduled], "TRIAL", NOW)
    assert entitlement.quota_limit == "80"
    assert entitlement.enabled is True


@pytest.mark.parametrize(
    "revisions",
    [
        [],
        [revision(initial_plans(NOW)[1])],
        [revision(plan(), effective_at=NOW + timedelta(days=1))],
    ],
    ids=["empty-catalog", "code-mismatch", "not-yet-effective"],
)
def test_missing_active_plan_is_rejected(revisions: list[PlanRevision]) -> None:
    with pytest.raises(ForbiddenError):
        resolve_entitlement(revisions, "TRIAL", NOW)


def test_archived_plan_revisions_do_not_win() -> None:
    active = revision(plan(entitlements=[ai_run(quota_limit="50")]), version=1)
    archived = revision(
        plan(status="ARCHIVED", entitlements=[ai_run(quota_limit="999")]), version=2
    )
    entitlement = resolve_entitlement([active, archived], "TRIAL", NOW)
    assert entitlement.quota_limit == "50"
    with pytest.raises(ForbiddenError):
        resolve_entitlement([archived], "TRIAL", NOW)


@pytest.mark.parametrize(
    "entitlements",
    [
        [ai_run(enabled=False, quota_limit=None)],
        [
            PlanEntitlement(
                feature_code="reports.export",
                metric_code=None,
                enabled=True,
                quota_limit=None,
                reset_policy="NEVER",
            )
        ],
        [],
    ],
    ids=["disabled", "missing-feature", "empty-entitlements"],
)
def test_unusable_ai_run_entitlement_is_rejected(entitlements: list[PlanEntitlement]) -> None:
    revisions = [revision(plan(entitlements=entitlements))]
    with pytest.raises(ForbiddenError):
        resolve_entitlement(revisions, "TRIAL", NOW)


def test_monthly_window_is_utc_calendar_month() -> None:
    assert usage_window(NOW, "MONTHLY") == "2027-01"
    jakarta = datetime(2027, 1, 1, 0, 30, tzinfo=timezone(timedelta(hours=7)))
    assert usage_window(jakarta, "MONTHLY") == "2026-12"


@pytest.mark.parametrize("policy", ["NEVER", "BILLING_PERIOD", "YEARLY"])
def test_non_monthly_windows_use_utc_day(policy: str) -> None:
    assert usage_window(NOW, policy) == "2027-01-15"
    jakarta = datetime(2027, 1, 1, 0, 30, tzinfo=timezone(timedelta(hours=7)))
    assert usage_window(jakarta, policy) == "2026-12-31"


def test_grant_maps_entitlement_to_quota_and_window() -> None:
    revisions = [revision(plan(entitlements=[ai_run(quota_limit="2500")]))]
    grant = plan_grant(revisions, "TRIAL", NOW)
    assert grant.feature_code == "ai.run"
    assert grant.limit == 2500
    assert grant.window == "2027-01"


def test_unlimited_entitlement_grants_no_limit() -> None:
    revisions = [revision(plan(entitlements=[ai_run(quota_limit=None)]))]
    grant = plan_grant(revisions, "TRIAL", NOW)
    assert grant.limit is None
    assert grant.window == "2027-01"


@dataclass
class MemoryUsage:
    now: datetime
    db: MagicMock = field(default_factory=MagicMock)
    records: dict[UUID, dict[str, Any]] = field(default_factory=dict)

    async def lookup(self, kind: str, key: UUID) -> dict[str, Any] | None:
        return self.records.get(key)

    async def find(self, kind: str, **filters: str) -> list[dict[str, Any]]:
        return [
            row
            for row in self.records.values()
            if all(row.get(name) == value for name, value in filters.items())
        ]

    async def put(self, kind: str, key: UUID, value: dict[str, Any]) -> None:
        self.records[key] = value


def usage_record(day: str, period: str, status: str) -> dict[str, Any]:
    return {
        "account": str(ACCOUNT),
        "day": day,
        "period": period,
        "status": status,
        "operation": "previous",
    }


def operation(*, operation_id: str = "chat:test", quantity: int = 1) -> UsageOperation:
    return UsageOperation(BUSINESS, ACCOUNT, operation_id, "test", quantity=quantity)


def meter(plan_code: str = "TRIAL") -> DevelopmentMeter:
    return DevelopmentMeter(MagicMock(), "pm-evidence", plan_code)


@contextmanager
def metered_catalog(memory: MemoryUsage, revisions: list[PlanRevision]) -> Iterator[None]:
    with (
        patch.object(DevelopmentMeter, "scope", AsyncMock(return_value=memory)),
        patch("oxii.modules.copilot.development.require_processing", AsyncMock()),
        patch("oxii.modules.billing.repository.catalog", AsyncMock(return_value=revisions)),
    ):
        yield


async def test_reserve_rejects_when_monthly_quota_is_exhausted() -> None:
    memory = MemoryUsage(now=NOW)
    memory.records[uuid4()] = usage_record("2027-01-02", "2027-01", "COMMITTED")
    memory.records[uuid4()] = usage_record("2027-01-14", "2027-01", "FAILED")
    memory.records[uuid4()] = usage_record("2026-12-31", "2026-12", "COMMITTED")
    revisions = [revision(plan(entitlements=[ai_run(quota_limit="2")]))]
    with metered_catalog(memory, revisions):
        assert (await meter().reserve(operation())).status == "REJECTED"


async def test_reserve_counts_stored_usage_within_window() -> None:
    memory = MemoryUsage(now=NOW)
    memory.records[uuid4()] = usage_record("2027-01-14", "2027-01", "COMMITTED")
    revisions = [revision(plan(entitlements=[ai_run(quota_limit="2")]))]
    with metered_catalog(memory, revisions):
        first = await meter().reserve(operation(operation_id="chat:a"))
        second = await meter().reserve(operation(operation_id="chat:b"))
    assert first.status == "RESERVED"
    assert second.status == "REJECTED"
    assert memory.records[first.reservation_id]["period"] == "2027-01"
    assert memory.records[first.reservation_id]["day"] == "2027-01-15"


async def test_daily_window_only_counts_current_day() -> None:
    memory = MemoryUsage(now=NOW)
    memory.records[uuid4()] = usage_record("2027-01-14", "2027-01-14", "COMMITTED")
    revisions = [revision(plan(entitlements=[ai_run(quota_limit="1", reset_policy="NEVER")]))]
    with metered_catalog(memory, revisions):
        first = await meter().reserve(operation(operation_id="chat:a"))
        second = await meter().reserve(operation(operation_id="chat:b"))
    assert first.status == "RESERVED"
    assert memory.records[first.reservation_id]["period"] == "2027-01-15"
    assert second.status == "REJECTED"


async def test_unlimited_plan_never_rejects_on_volume() -> None:
    memory = MemoryUsage(now=NOW)
    for _ in range(3):
        memory.records[uuid4()] = usage_record("2027-01-14", "2027-01", "COMMITTED")
    revisions = [revision(plan(entitlements=[ai_run(quota_limit=None)]))]
    with metered_catalog(memory, revisions):
        assert (await meter().reserve(operation())).status == "RESERVED"


async def test_duplicate_operation_returns_duplicate() -> None:
    memory = MemoryUsage(now=NOW)
    revisions = [revision(plan())]
    with metered_catalog(memory, revisions):
        assert (await meter().reserve(operation())).status == "RESERVED"
        assert (await meter().reserve(operation())).status == "DUPLICATE"


async def test_non_unit_quantity_is_rejected() -> None:
    memory = MemoryUsage(now=NOW)
    revisions = [revision(plan())]
    with metered_catalog(memory, revisions):
        assert (await meter().reserve(operation(quantity=2))).status == "REJECTED"


async def test_reserve_fails_closed_when_plan_is_missing() -> None:
    memory = MemoryUsage(now=NOW)
    with metered_catalog(memory, []), pytest.raises(ForbiddenError):
        await meter().reserve(operation())


async def test_reserve_fails_closed_when_entitlement_is_disabled() -> None:
    memory = MemoryUsage(now=NOW)
    revisions = [revision(plan(entitlements=[ai_run(enabled=False, quota_limit=None)]))]
    with metered_catalog(memory, revisions), pytest.raises(ForbiddenError):
        await meter().reserve(operation())


async def test_reserve_fails_closed_for_wrong_plan_code() -> None:
    memory = MemoryUsage(now=NOW)
    revisions = [revision(initial_plans(NOW)[1])]
    with metered_catalog(memory, revisions), pytest.raises(ForbiddenError):
        await meter(plan_code="PROFESSIONAL").reserve(operation())


async def test_resolver_grants_context_from_plan() -> None:
    from tests.unit.test_agent_context import SpyProvider

    memory = MemoryUsage(now=NOW)
    memory.records[uuid4()] = usage_record("2027-01-14", "2027-01", "COMMITTED")
    revisions = [revision(plan(entitlements=[ai_run(quota_limit="50")]))]
    job = JobIdentity(job_id=uuid4(), user_id=ACCOUNT, tenant_id=BUSINESS)
    with metered_catalog(memory, revisions):
        context = await meter().resolver(SpyProvider())(job)
    assert context.entitlements == frozenset({"ai.run"})
    assert context.quota_remaining == 49
    assert context.subscription_status == "TRIALING"
    assert context.business_slug == "pm-evidence"
    assert context.policy.allows("ai.run")


async def test_resolver_fails_closed_without_enabled_plan() -> None:
    from tests.unit.test_agent_context import SpyProvider

    memory = MemoryUsage(now=NOW)
    revisions = [revision(plan(entitlements=[ai_run(enabled=False, quota_limit=None)]))]
    job = JobIdentity(job_id=uuid4(), user_id=ACCOUNT, tenant_id=BUSINESS)
    with metered_catalog(memory, revisions), pytest.raises(ForbiddenError):
        await meter().resolver(SpyProvider())(job)
