from __future__ import annotations

from decimal import Decimal

import pytest

from oxii.core.errors import AppError
from oxii.modules.automation_policy.domain import (
    can_activate_revision,
    compute_request_hash,
    is_authorized_policy_role,
    normalize_amount,
    normalize_currency,
    normalize_idempotency_key,
    normalize_policy_key,
    normalize_reason,
    reject_nul_bytes,
    validate_policy_thresholds,
)


def test_validate_thresholds_allows_zero_and_equal_bounds() -> None:
    limit_val, threshold_val, max_actions = validate_policy_thresholds(
        spending_limit_amount=Decimal("0"),
        requires_approval_above=Decimal("0"),
        max_actions_per_day=1,
    )
    assert limit_val == Decimal("0.00")
    assert threshold_val == Decimal("0.00")
    assert max_actions == 1


@pytest.mark.parametrize(
    ("limit_amount", "threshold_amount", "max_actions"),
    [
        (Decimal("-0.01"), Decimal("0"), 10),
        (Decimal("-0.004"), Decimal("0"), 10),
        (Decimal("1000"), Decimal("-0.001"), 10),
        (Decimal("1000"), Decimal("-1"), 10),
        (Decimal("-500"), Decimal("-100"), 10),
        (Decimal("1e100"), Decimal("0"), 10),
        (Decimal("100"), Decimal("100.01"), 10),
        (Decimal("100"), Decimal("50"), 0),
        (Decimal("100"), Decimal("50"), 10001),
        (Decimal("NaN"), Decimal("0"), 5),
        (Decimal("Infinity"), Decimal("0"), 5),
    ],
)
def test_validate_thresholds_rejects_invalid_inputs(
    limit_amount: Decimal,
    threshold_amount: Decimal,
    max_actions: int,
) -> None:
    with pytest.raises(AppError) as exc_info:
        validate_policy_thresholds(
            spending_limit_amount=limit_amount,
            requires_approval_above=threshold_amount,
            max_actions_per_day=max_actions,
        )
    assert exc_info.value.status_code == 422


def test_normalize_amount_rejects_sub_cent_negative_and_huge_exponent() -> None:
    with pytest.raises(AppError):
        normalize_amount(Decimal("-0.004"), "spending_limit_amount")
    with pytest.raises(AppError):
        normalize_amount(Decimal("1e100"), "spending_limit_amount")
    assert normalize_amount(Decimal("12.345"), "spending_limit_amount") == Decimal("12.34")


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("owner", True),
        ("admin", False),
        ("user", True),
        ("USER", True),
        ("ADMIN", False),
        ("Admin", False),
        ("AdMiN", False),
        ("Owner", False),
        ("member", False),
        ("viewer", False),
        ("", False),
    ],
)
def test_is_authorized_policy_role_is_case_sensitive(role: str, expected: bool) -> None:
    assert is_authorized_policy_role(role) is expected


def test_can_activate_revision_only_draft_or_paused() -> None:
    assert can_activate_revision("draft") is True
    assert can_activate_revision("paused") is True
    assert can_activate_revision("active") is False
    assert can_activate_revision("superseded") is False
    assert can_activate_revision("unknown") is False


def test_normalizers_reject_nul_and_hash_is_deterministic() -> None:
    assert normalize_currency(" idr ") == "IDR"
    assert normalize_currency("usd") == "USD"
    with pytest.raises(AppError):
        normalize_currency("EUR")

    assert normalize_policy_key(" Spending_Approval_Limit ") == "spending_approval_limit"
    with pytest.raises(AppError):
        normalize_policy_key("   ")
    with pytest.raises(AppError):
        reject_nul_bytes("bad\x00value", "name")

    assert normalize_idempotency_key("  abc-123  ") == "abc-123"
    with pytest.raises(AppError):
        normalize_idempotency_key("   ")
    with pytest.raises(AppError):
        normalize_idempotency_key("abc\x00123")

    assert normalize_reason("   ") is None
    assert normalize_reason("  ok  ") == "ok"
    with pytest.raises(AppError):
        normalize_reason("bad\x00reason")

    first = compute_request_hash("op", "100.00", True, None)
    second = compute_request_hash("op", "100.00", True, None)
    different = compute_request_hash("op", "101.00", True, None)
    assert first == second
    assert first != different
