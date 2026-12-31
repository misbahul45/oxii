from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import AppError
from oxii.modules.billing.schemas import PlanChange
from oxii.modules.billing.seed import initial_plans
from oxii.modules.billing.service import revise

pytestmark = pytest.mark.unit
now = datetime(2027, 1, 1, tzinfo=UTC)
plan = initial_plans(now)[2]
right = plan.entitlements[0].model_dump()
body: dict[str, Any] = {
    "plan_id": plan.plan_id,
    "expected_version": 1,
    "price": {"amount": "275000", "currency": "IDR"},
    "effective_at": None,
    "reason": "Review annual costs",
    "confirm": True,
}


@pytest.mark.parametrize(
    "invalid",
    [
        {"role": "ADMIN"},
        {"tenant_id": str(uuid4())},
        {"reason": " "},
        {"confirm": 1},
        {"confirm": False},
        {"expected_version": True},
        {"price": {"amount": "0.5", "currency": "IDR"}},
        {"price": {"amount": "-1", "currency": "IDR"}},
        {"effective_at": "2027-02-30T00:00:00Z"},
        {"effective_at": "2027-01-01T01:00:00"},
        {"entitlement_changes": [right, dict(right, quota_limit="2")]},
        {"entitlement_changes": [dict(right, enabled=False)]},
        {"entitlement_changes": [dict(right, quota_limit="0")]},
    ],
)
def test_reject_invalid_plan_change(invalid: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        PlanChange.model_validate(body | invalid)


def test_explicit_unlimited_and_disabled_are_distinct() -> None:
    for enabled in (False, True):
        edit = dict(right, enabled=enabled, quota_limit=None)
        change = PlanChange.model_validate(dict(body, entitlement_changes=[edit]))
        updated = revise(plan, change, now)
        assert updated.entitlements[0].enabled is enabled
        assert updated.entitlements[0].quota_limit is None
        assert updated.price.amount == "275000"
        assert plan.price.amount == "250000"
        assert plan.entitlements[0].quota_limit == "2500"


def test_reject_unknown_right_no_change_and_backdating() -> None:
    for edits in (
        {"entitlement_changes": [dict(right, feature_code="unknown")]},
        {"price": plan.price},
        {"effective_at": now.isoformat().replace("+00:00", "Z")},
    ):
        with pytest.raises(AppError) as error:
            revise(plan, PlanChange.model_validate(body | edits), now)
        assert error.value.status_code == 422
    assert revise(plan, PlanChange.model_validate(body), now + timedelta(days=1)).effective_at > now


def test_only_trial_is_free() -> None:
    trial = initial_plans(now)[0]
    for target, amount in ((trial, "100"), (plan, "0")):
        change = PlanChange.model_validate(
            dict(body, plan_id=target.plan_id, price={"amount": amount, "currency": "IDR"})
        )
        with pytest.raises(AppError) as error:
            revise(target, change, now)
        assert error.value.status_code == 422
