from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from oxii.core.errors import AppError
from oxii.modules.approval.domain import (
    can_transition_from_pending,
    compute_payload_hash,
    compute_request_hash,
    is_authorized_approval_role,
    is_high_risk,
    is_reauth_fresh,
    normalize_idempotency_key,
    normalize_reason,
    normalize_status_filter,
    reject_nul_bytes,
)


def test_payload_hash_is_canonical_and_rejects_nan() -> None:
    first = compute_payload_hash({"b": 2, "a": 1})
    second = compute_payload_hash({"a": 1, "b": 2})
    changed = compute_payload_hash({"a": 1, "b": 3})
    assert len(first) == 64
    assert first == second
    assert first != changed
    with pytest.raises(ValueError):
        compute_payload_hash({"amount": float("nan")})


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("owner", True),
        ("admin", False),
        ("user", True),
        ("USER", True),
        ("ADMIN", False),
        ("Admin", False),
        ("agent", False),
        ("system", False),
        ("member", False),
        ("", False),
    ],
)
def test_is_authorized_approval_role_is_case_sensitive(role: str, expected: bool) -> None:
    assert is_authorized_approval_role(role) is expected


def test_high_risk_financial_thresholds_and_reauth_freshness() -> None:
    now = datetime.now(UTC)
    assert is_high_risk("high", False) is True
    assert is_high_risk("critical", False) is True
    assert is_high_risk("low", True) is True
    assert is_high_risk("low", False, Decimal("10000000"), "IDR") is True
    assert is_high_risk("low", False, Decimal("9999999"), "IDR") is False
    assert is_high_risk("low", False, Decimal("1000"), "USD") is True
    assert is_high_risk("low", False, Decimal("999"), "USD") is False
    assert is_reauth_fresh(None, now=now) is False
    assert is_reauth_fresh(now - timedelta(minutes=2), now=now) is True
    assert is_reauth_fresh(now - timedelta(minutes=20), now=now) is False
    assert is_reauth_fresh(now + timedelta(minutes=5), now=now) is False


def test_state_transition_and_normalizers() -> None:
    assert can_transition_from_pending("pending") is True
    for terminal in ("approved", "rejected", "revision_requested", "canceled", "expired"):
        assert can_transition_from_pending(terminal) is False

    assert normalize_status_filter(None) is None
    assert normalize_status_filter("all") is None
    assert normalize_status_filter("pending") == "pending"
    with pytest.raises(AppError):
        normalize_status_filter("bogus")

    assert normalize_idempotency_key("  key-123  ") == "key-123"
    with pytest.raises(AppError):
        normalize_idempotency_key("   ")
    with pytest.raises(AppError):
        reject_nul_bytes("bad\x00input", "reason")

    assert normalize_reason("   ") is None
    assert normalize_reason("  alasan  ") == "alasan"
    assert compute_request_hash("a", 1) != compute_request_hash("a", 2)
