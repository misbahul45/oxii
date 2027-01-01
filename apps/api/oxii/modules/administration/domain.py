from __future__ import annotations

from enum import StrEnum

REVIEWED_EVENT = "administration.reviewed.v1"
SUPPORT_ACCESS_REVOKED_EVENT = "administration.support_access_revoked.v1"
ACCOUNT_VERIFIED_EVENT = "accounts.verified.v1"
ADJUSTMENT_VERIFIED_EVENT = "adjustments.verified.v1"

REVIEW_OPERATION = "administration.review"
REVOKE_OPERATION = "administration.revoke"
ACCOUNT_SUSPEND_OPERATION = "administration.account_suspend"
ACCOUNT_RESTORE_OPERATION = "administration.account_restore"
ADJUSTMENT_OPERATION = "administration.adjustment"

GRANT_STATUS_REQUESTED = "requested"
GRANT_STATUS_GRANTED = "granted"
GRANT_STATUS_REVOKED = "revoked"

ACTION_SUPPORT_ACCESS_GRANTED = "support_access_granted"
ACTION_SUPPORT_ACCESS_REVOKED = "support_access_revoked"
ACTION_ACCOUNT_SUSPENDED = "account.suspended"
ACTION_ACCOUNT_RESTORED = "account.restored"
ACTION_SUBSCRIPTION_ADJUSTED = "subscription.adjusted"

SUPPORT_ACCESS_PURPOSE = "support_access"

ADJUSTABLE_SUBSCRIPTION_FIELDS = ("status", "period_end")
SUBSCRIPTION_STATUSES = (
    "TRIALING",
    "PENDING_PAYMENT",
    "ACTIVE",
    "PAST_DUE",
    "CANCELED",
    "EXPIRED",
)


class AdjustmentTarget(StrEnum):
    SUBSCRIPTION = "subscription"
