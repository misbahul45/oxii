from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import pytest
from pydantic import ValidationError

from oxii.modules.billing.schemas import FinishUsageRequest, PlanEntitlement, UsageRequest
from oxii.modules.billing.seed import initial_plans
from oxii.modules.billing.service import (
    add_months,
    entitlement_for_metric,
    metering_window,
    month_window,
    remaining,
)

pytestmark = pytest.mark.unit
now = datetime(2027, 6, 15, 9, 30, tzinfo=UTC)
period_start = datetime(2027, 6, 10, tzinfo=UTC)
period_end = datetime(2027, 7, 10, tzinfo=UTC)


def entitlement(limit: str | None, policy: str) -> PlanEntitlement:
    return PlanEntitlement(
        feature_code="ai.run",
        metric_code="AI_REQUEST",
        enabled=True,
        quota_limit=limit,
        reset_policy=policy,
    )


@pytest.mark.parametrize(
    ("moment", "window_start", "window_end"),
    [
        (
            datetime(2027, 1, 15, 10, 30, tzinfo=UTC),
            datetime(2027, 1, 1, tzinfo=UTC),
            datetime(2027, 2, 1, tzinfo=UTC),
        ),
        (
            datetime(2027, 12, 31, 23, 59, 59, 999999, tzinfo=UTC),
            datetime(2027, 12, 1, tzinfo=UTC),
            datetime(2028, 1, 1, tzinfo=UTC),
        ),
        (
            datetime(2028, 2, 29, 12, 0, tzinfo=UTC),
            datetime(2028, 2, 1, tzinfo=UTC),
            datetime(2028, 3, 1, tzinfo=UTC),
        ),
        (
            datetime(2027, 3, 1, 0, 0, tzinfo=UTC),
            datetime(2027, 3, 1, tzinfo=UTC),
            datetime(2027, 4, 1, tzinfo=UTC),
        ),
    ],
)
def test_month_window_uses_utc_calendar(
    moment: datetime, window_start: datetime, window_end: datetime
) -> None:
    assert month_window(moment) == (window_start, window_end)


def test_month_window_converts_non_utc_offsets() -> None:
    jakarta = datetime(2027, 1, 1, 5, 0, tzinfo=timezone(timedelta(hours=7)))
    assert month_window(jakarta) == (
        datetime(2026, 12, 1, tzinfo=UTC),
        datetime(2027, 1, 1, tzinfo=UTC),
    )


def test_month_window_rejects_naive_time() -> None:
    with pytest.raises(ValueError):
        month_window(datetime(2027, 1, 15))


def test_metering_window_follows_reset_policy() -> None:
    assert metering_window(entitlement("50", "MONTHLY"), period_start, period_end, now) == (
        datetime(2027, 6, 1, tzinfo=UTC),
        datetime(2027, 7, 1, tzinfo=UTC),
    )
    assert metering_window(entitlement("50", "BILLING_PERIOD"), period_start, period_end, now) == (
        period_start,
        period_end,
    )
    assert metering_window(entitlement(None, "MONTHLY"), period_start, period_end, now) == (
        datetime(2027, 6, 1, tzinfo=UTC),
        datetime(2027, 7, 1, tzinfo=UTC),
    )
    assert metering_window(entitlement(None, "NEVER"), period_start, period_end, now) == (
        period_start,
        period_end,
    )


@pytest.mark.parametrize("policy", ["NEVER", "YEARLY"])
def test_metering_window_rejects_capped_unsupported_policies(policy: str) -> None:
    assert metering_window(entitlement("50", policy), period_start, period_end, now) is None


def test_remaining_quota_is_never_negative() -> None:
    assert remaining(None, 10) is None
    assert remaining(50, 10) == 40
    assert remaining(50, 50) == 0
    assert remaining(50, 60) == 0


def test_entitlement_lookup_by_metric() -> None:
    plan = initial_plans(now)[0]
    found = entitlement_for_metric(plan, "AI_REQUEST")
    assert found is plan.entitlements[0]
    assert entitlement_for_metric(plan, "UNKNOWN") is None


def test_add_months_clamps_to_the_last_day() -> None:
    assert add_months(datetime(2027, 1, 31, tzinfo=UTC), 1) == datetime(2027, 2, 28, tzinfo=UTC)
    assert add_months(datetime(2028, 2, 29, tzinfo=UTC), 12) == datetime(2029, 2, 28, tzinfo=UTC)
    assert add_months(datetime(2027, 5, 15, 8, 0, tzinfo=UTC), 1) == datetime(
        2027, 6, 15, 8, 0, tzinfo=UTC
    )
    assert add_months(datetime(2027, 12, 15, tzinfo=UTC), 1) == datetime(2028, 1, 15, tzinfo=UTC)


@pytest.mark.parametrize(
    "invalid",
    [
        {"metric_code": "", "quantity": 1},
        {"metric_code": " ", "quantity": 1},
        {"metric_code": "AI REQUEST", "quantity": 1},
        {"metric_code": "STORAGE_BYTE", "quantity": 1},
        {"metric_code": "x" * 81, "quantity": 1},
        {"quantity": 0},
        {"quantity": -1},
        {"quantity": 1.5},
        {"quantity": "1"},
        {"quantity": True},
        {"metric_code": "AI_REQUEST", "quantity": 1, "extra": 1},
    ],
)
def test_reject_invalid_usage_request(invalid: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        UsageRequest.model_validate(invalid)


def test_usage_request_defaults_and_config() -> None:
    request = UsageRequest.model_validate({})
    assert request.metric_code == "AI_REQUEST"
    assert request.quantity == 1
    assert request.model_config["extra"] == "forbid"
    assert request.model_config["frozen"] is True


@pytest.mark.parametrize("outcome", ["committed", "", None, 1, "CANCELLED"])
def test_reject_invalid_finish_outcome(outcome: Any) -> None:
    with pytest.raises(ValidationError):
        FinishUsageRequest.model_validate({"outcome": outcome})


@pytest.mark.parametrize("outcome", ["COMMITTED", "FAILED"])
def test_accept_finish_outcome(outcome: str) -> None:
    assert FinishUsageRequest.model_validate({"outcome": outcome}).outcome == outcome
