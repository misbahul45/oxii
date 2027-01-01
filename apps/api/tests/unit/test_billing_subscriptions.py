from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.modules.billing.schemas import (
    ACTIVE_PERIOD_STATUSES,
    QUOTA_RIGHTS_STATUSES,
    SubscriptionRequest,
)
from oxii.modules.billing.service import can_transition, overlaps

pytestmark = pytest.mark.unit
start = datetime(2027, 1, 10, tzinfo=UTC)
fortnight = timedelta(days=14)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("TRIALING", "CANCELED"),
        ("TRIALING", "EXPIRED"),
        ("PENDING_PAYMENT", "ACTIVE"),
        ("PENDING_PAYMENT", "PAST_DUE"),
        ("PENDING_PAYMENT", "CANCELED"),
        ("PENDING_PAYMENT", "EXPIRED"),
        ("ACTIVE", "PAST_DUE"),
        ("ACTIVE", "CANCELED"),
        ("ACTIVE", "EXPIRED"),
        ("PAST_DUE", "ACTIVE"),
        ("PAST_DUE", "CANCELED"),
        ("PAST_DUE", "EXPIRED"),
        ("CANCELED", "EXPIRED"),
    ],
)
def test_state_machine_allows_documented_edges(current: str, target: str) -> None:
    assert can_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("EXPIRED", "ACTIVE"),
        ("EXPIRED", "PENDING_PAYMENT"),
        ("EXPIRED", "CANCELED"),
        ("EXPIRED", "EXPIRED"),
        ("ACTIVE", "TRIALING"),
        ("ACTIVE", "PENDING_PAYMENT"),
        ("ACTIVE", "ACTIVE"),
        ("TRIALING", "ACTIVE"),
        ("TRIALING", "PAST_DUE"),
        ("TRIALING", "TRIALING"),
        ("PENDING_PAYMENT", "TRIALING"),
        ("CANCELED", "ACTIVE"),
        ("CANCELED", "PENDING_PAYMENT"),
        ("CANCELED", "TRIALING"),
        ("PAST_DUE", "PENDING_PAYMENT"),
    ],
)
def test_state_machine_rejects_undocumented_edges(current: str, target: str) -> None:
    assert not can_transition(current, target)


def test_active_period_statuses_and_quota_rights_are_distinct_sets() -> None:
    assert set(ACTIVE_PERIOD_STATUSES) == {"TRIALING", "PENDING_PAYMENT", "ACTIVE", "PAST_DUE"}
    assert set(QUOTA_RIGHTS_STATUSES) == {"TRIALING", "ACTIVE", "PAST_DUE", "CANCELED"}
    assert "PENDING_PAYMENT" not in QUOTA_RIGHTS_STATUSES
    assert "CANCELED" not in ACTIVE_PERIOD_STATUSES


def test_overlap_detects_tumbling_periods() -> None:
    end = start + fortnight
    assert overlaps(start, end, start, end)
    assert overlaps(start, end, start + timedelta(days=1), end + timedelta(days=1))
    assert overlaps(start, end, start - timedelta(days=1), start + timedelta(days=1))
    assert not overlaps(start, end, end, end + fortnight)
    assert not overlaps(start, end, end + timedelta(days=1), end + fortnight)
    assert not overlaps(start, end, start - fortnight, start)


@pytest.mark.parametrize(
    "invalid",
    [
        {"plan_id": str(uuid4())},
        {"plan_id": str(uuid4()), "plan_version": 1},
        {"plan_id": str(uuid4()), "expected_version": 1},
        {"plan_version": 1},
        {"expected_version": 1},
        {"plan_id": str(uuid4()), "plan_version": "1", "expected_version": 1},
        {"plan_id": str(uuid4()), "plan_version": True, "expected_version": 1},
        {"plan_id": str(uuid4()), "plan_version": 0, "expected_version": 1},
        {"plan_id": str(uuid4()), "plan_version": 1, "expected_version": 0},
        {"plan_id": "not-a-uuid", "plan_version": 1, "expected_version": 1},
        {"plan_id": str(uuid4()), "plan_version": 1, "expected_version": 1, "note": "extra"},
    ],
)
def test_reject_invalid_subscription_request(invalid: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        SubscriptionRequest.model_validate(invalid)


def test_accept_bare_and_complete_subscription_request() -> None:
    assert SubscriptionRequest.model_validate({}).plan_id is None
    full = SubscriptionRequest.model_validate(
        {"plan_id": str(uuid4()), "plan_version": 2, "expected_version": 3}
    )
    assert full.plan_version == 2
    assert full.expected_version == 3
    assert full.model_config["extra"] == "forbid"
    assert full.model_config["frozen"] is True
