from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy.exc import IntegrityError

from oxii.core.errors import AppError, ErrorCode

APPROVAL_APPROVED_EVENT = "approval.approved.v1"
APPROVAL_REJECTED_EVENT = "approval.rejected.v1"
APPROVAL_REVISION_EVENT = "approval.revision_requested.v1"
APPROVAL_DENIED_AUDIT_EVENT = "approval.denied.v1"
APPROVAL_REPLAYED_AUDIT_EVENT = "approval.replayed.v1"
ALLOWED_STATUS_FILTERS = frozenset(
    {"all", "pending", "approved", "rejected", "revision_requested", "canceled", "expired"}
)
HIGH_RISK_LEVELS = frozenset({"high", "critical"})
HIGH_RISK_COST_IDR = Decimal("10000000")
HIGH_RISK_COST_USD = Decimal("1000")
EXACT_AUTHORIZED_APPROVAL_ROLES = frozenset({"owner", "user", "USER"})
MAX_IDEMPOTENCY_KEY_LENGTH = 128
DEFAULT_REAUTH_WINDOW_SECONDS = 900
MAX_APPROVAL_TTL_HOURS = 24


def is_authorized_approval_role(role: str) -> bool:
    cleaned = role.strip()
    if cleaned == "ADMIN":
        return False
    return cleaned in EXACT_AUTHORIZED_APPROVAL_ROLES


def reject_nul_bytes(raw: str, field_name: str) -> str:
    if "\x00" in raw:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            f"{field_name} contains invalid control characters",
            422,
        )
    return raw


def is_unique_violation(exc: IntegrityError) -> bool:
    sqlstate = getattr(exc.orig, "sqlstate", None)
    if sqlstate == "23505":
        return True
    cause = getattr(exc.orig, "__cause__", None)
    return getattr(cause, "sqlstate", None) == "23505"


def normalize_idempotency_key(raw: str) -> str:
    key = reject_nul_bytes(raw, "Idempotency-Key").strip()
    if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Idempotency-Key must be a non-empty value of at most 128 characters",
            422,
        )
    return key


def normalize_reason(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = reject_nul_bytes(raw, "reason").strip()
    return cleaned or None


def normalize_status_filter(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = reject_nul_bytes(raw, "status").strip().lower()
    if not cleaned or cleaned == "all":
        return None
    if cleaned not in ALLOWED_STATUS_FILTERS:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid approval status filter", 422)
    return cleaned


def compute_payload_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_request_hash(*parts: object) -> str:
    serialized = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def is_high_risk(
    risk_level: str,
    reauth_required: bool,
    estimated_cost_amount: Decimal = Decimal("0"),
    currency: str = "IDR",
) -> bool:
    if reauth_required or risk_level.strip().lower() in HIGH_RISK_LEVELS:
        return True
    code = currency.strip().upper()
    if code == "USD":
        return estimated_cost_amount >= HIGH_RISK_COST_USD
    return estimated_cost_amount >= HIGH_RISK_COST_IDR


def is_reauth_fresh(
    reauthenticated_at: datetime | None,
    *,
    now: datetime,
    max_age_seconds: int = DEFAULT_REAUTH_WINDOW_SECONDS,
) -> bool:
    if reauthenticated_at is None:
        return False
    ts = reauthenticated_at
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    if ts > now + timedelta(seconds=30):
        return False
    return (now - ts) <= timedelta(seconds=max_age_seconds)


def can_transition_from_pending(status: str) -> bool:
    return status == "pending"


def effective_expires_at(created_at: datetime, expires_at: datetime) -> datetime:
    created = created_at if created_at.tzinfo is not None else created_at.replace(tzinfo=UTC)
    expires = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=UTC)
    capped = created + timedelta(hours=MAX_APPROVAL_TTL_HOURS)
    return min(expires, capped)


def is_approval_expired(
    created_at: datetime,
    expires_at: datetime,
    *,
    now: datetime,
) -> bool:
    current = now if now.tzinfo is not None else now.replace(tzinfo=UTC)
    return effective_expires_at(created_at, expires_at) <= current
