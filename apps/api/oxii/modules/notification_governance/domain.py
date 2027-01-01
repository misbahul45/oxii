from __future__ import annotations

import hashlib
import json

from sqlalchemy.exc import IntegrityError

from oxii.core.errors import AppError, ErrorCode

NOTIFICATION_READ_EVENT = "notifications.read.v1"
PREFERENCES_UPDATED_EVENT = "notification.preferences_updated.v1"
ALLOWED_CATEGORIES = (
    "approval_requests",
    "policy_changes",
    "security_alerts",
    "system_updates",
)
ALLOWED_CATEGORY_SET = frozenset(ALLOWED_CATEGORIES)
AVAILABLE_CHANNELS = ("in_app", "email")
AVAILABLE_CHANNEL_SET = frozenset(AVAILABLE_CHANNELS)
ALLOWED_STATUS_FILTERS = frozenset({"all", "unread", "read"})
EXACT_AUTHORIZED_NOTIFICATION_ROLES = frozenset({"owner", "user", "USER"})
MAX_IDEMPOTENCY_KEY_LENGTH = 128


def is_authorized_notification_role(role: str) -> bool:
    cleaned = role.strip()
    if cleaned == "ADMIN":
        return False
    return cleaned in EXACT_AUTHORIZED_NOTIFICATION_ROLES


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


def normalize_category(raw: str) -> str:
    cleaned = reject_nul_bytes(raw, "category").strip().lower()
    if cleaned not in ALLOWED_CATEGORY_SET:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Unknown notification category", 422)
    return cleaned


def normalize_channel(raw: str) -> str:
    cleaned = reject_nul_bytes(raw, "channel").strip().lower()
    if cleaned not in AVAILABLE_CHANNEL_SET:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Notification channel is unavailable", 422)
    return cleaned


def normalize_status_filter(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = reject_nul_bytes(raw, "status").strip().lower()
    if not cleaned or cleaned == "all":
        return None
    if cleaned not in ALLOWED_STATUS_FILTERS:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid status filter", 422)
    return cleaned


def is_safe_action_url(url: str | None) -> bool:
    if url is None:
        return False
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return False
    cleaned = url.strip()
    if not cleaned or not cleaned.startswith("/"):
        return False
    if cleaned.startswith("//"):
        return False
    return not ("://" in cleaned or "\\" in cleaned)


def should_deliver_notification(
    preferences: dict[tuple[str, str], bool],
    *,
    category: str,
    channel: str,
) -> bool:
    if category not in ALLOWED_CATEGORY_SET or channel not in AVAILABLE_CHANNEL_SET:
        return False
    return preferences.get((category, channel), True)


def compute_request_hash(*parts: object) -> str:
    serialized = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
