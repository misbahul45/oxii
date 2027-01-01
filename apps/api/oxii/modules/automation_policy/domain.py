from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.exc import IntegrityError

from oxii.core.errors import AppError, ErrorCode

DEFAULT_POLICY_KEY = "spending_approval_limit"
DEFAULT_POLICY_NAME = "Batas Persetujuan Pengeluaran"
POLICY_DRAFT_EVENT = "automation_policy.draft_saved.v1"
POLICY_ACTIVE_EVENT = "automation_policy.active.v1"
POLICY_ACTIVATED_EVENT = "automation.policy_activated.v1"
ALLOWED_CURRENCIES = frozenset({"IDR", "USD"})
EXACT_AUTHORIZED_POLICY_ROLES = frozenset({"owner", "user", "USER"})
ACTIVATABLE_STATUSES = frozenset({"draft", "paused"})
MAX_IDEMPOTENCY_KEY_LENGTH = 128
MAX_AMOUNT = Decimal("999999999999.99")


class PolicyStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    PAUSED = "paused"


def is_authorized_policy_role(role: str) -> bool:
    cleaned = role.strip()
    if cleaned == "ADMIN":
        return False
    return cleaned in EXACT_AUTHORIZED_POLICY_ROLES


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


def normalize_policy_key(raw: str) -> str:
    cleaned = reject_nul_bytes(raw, "policy_key").strip().lower()
    if not cleaned or len(cleaned) > 64:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Policy key must be non-empty", 422)
    return cleaned


def normalize_currency(raw: str) -> str:
    cleaned = reject_nul_bytes(raw, "currency").strip().upper()
    if cleaned not in ALLOWED_CURRENCIES:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Currency must be IDR or USD", 422)
    return cleaned


def normalize_reason(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = reject_nul_bytes(raw, "reason").strip()
    return cleaned or None


def normalize_amount(value: Decimal, field_label: str) -> Decimal:
    if not value.is_finite():
        raise AppError(ErrorCode.VALIDATION_ERROR, f"{field_label} must be a finite number", 422)
    if value < Decimal("0"):
        raise AppError(ErrorCode.VALIDATION_ERROR, f"{field_label} cannot be negative", 422)
    if value > MAX_AMOUNT:
        raise AppError(ErrorCode.VALIDATION_ERROR, f"{field_label} exceeds maximum allowed", 422)
    return value.quantize(Decimal("0.01"))


def validate_policy_thresholds(
    *,
    spending_limit_amount: Decimal,
    requires_approval_above: Decimal,
    max_actions_per_day: int,
) -> tuple[Decimal, Decimal, int]:
    limit_val = normalize_amount(spending_limit_amount, "spending_limit_amount")
    threshold_val = normalize_amount(requires_approval_above, "requires_approval_above")
    if threshold_val > limit_val:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "requires_approval_above cannot exceed spending_limit_amount",
            422,
        )
    if max_actions_per_day < 1 or max_actions_per_day > 10000:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "max_actions_per_day must be between 1 and 10000",
            422,
        )
    return limit_val, threshold_val, max_actions_per_day


def can_activate_revision(status: str) -> bool:
    return status in ACTIVATABLE_STATUSES


def compute_request_hash(*parts: object) -> str:
    serialized = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
