from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from oxii.core.errors import AppError, ErrorCode

DEFAULT_POLICY_VERSION = "2026-01"
AUTHORIZED_CONSENT_ROLES = frozenset({"owner", "admin", "user"})
REVOKE_OPTIONAL_EVENT = "settings_security.revoked.v1"
REVOKE_AI_EVENT = "privacy.ai_consent_revoked.v1"
GRANT_EVENT = "settings_security.granted.v1"


class ConsentCategory(StrEnum):
    OPTIONAL_PROCESSING = "optional_processing"
    OPTIONAL_AI = "optional_ai"


class ConsentDecision(StrEnum):
    GRANTED = "granted"
    REVOKED = "revoked"


class ConsentPurpose(StrEnum):
    OPTIONAL_ANALYTICS = "optional_analytics"
    OPTIONAL_PRODUCT_TELEMETRY = "optional_product_telemetry"
    OPTIONAL_MARKETING_INSIGHTS = "optional_marketing_insights"
    OPTIONAL_AI_PROCESSING = "optional_ai_processing"
    OPTIONAL_AI_TRAINING = "optional_ai_training"


@dataclass(frozen=True)
class PurposeSpec:
    purpose: ConsentPurpose
    label: str
    description: str
    category: ConsentCategory
    revoke_event: str
    consequence: str


PURPOSE_CATALOG: dict[ConsentPurpose, PurposeSpec] = {
    ConsentPurpose.OPTIONAL_ANALYTICS: PurposeSpec(
        purpose=ConsentPurpose.OPTIONAL_ANALYTICS,
        label="Optional analytics",
        description="Aggregate workspace usage analytics to improve reporting features.",
        category=ConsentCategory.OPTIONAL_PROCESSING,
        revoke_event=REVOKE_OPTIONAL_EVENT,
        consequence=(
            "Optional analytics collection stops immediately while core operations continue."
        ),
    ),
    ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY: PurposeSpec(
        purpose=ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        label="Product telemetry",
        description="Non-essential interaction telemetry used for product diagnostics.",
        category=ConsentCategory.OPTIONAL_PROCESSING,
        revoke_event=REVOKE_OPTIONAL_EVENT,
        consequence="Optional telemetry capture stops immediately without affecting security logs.",
    ),
    ConsentPurpose.OPTIONAL_MARKETING_INSIGHTS: PurposeSpec(
        purpose=ConsentPurpose.OPTIONAL_MARKETING_INSIGHTS,
        label="Marketing insights",
        description=(
            "Optional campaign attribution and recommendation insights for workspace offers."
        ),
        category=ConsentCategory.OPTIONAL_PROCESSING,
        revoke_event=REVOKE_OPTIONAL_EVENT,
        consequence="Optional marketing profiling and recommendation generation stop immediately.",
    ),
    ConsentPurpose.OPTIONAL_AI_PROCESSING: PurposeSpec(
        purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING,
        label="Optional AI processing",
        description="Optional AI-assisted drafting, summarization, and contextual recommendations.",
        category=ConsentCategory.OPTIONAL_AI,
        revoke_event=REVOKE_AI_EVENT,
        consequence=(
            "Subsequent optional AI processing requests are blocked until consent is granted again."
        ),
    ),
    ConsentPurpose.OPTIONAL_AI_TRAINING: PurposeSpec(
        purpose=ConsentPurpose.OPTIONAL_AI_TRAINING,
        label="Optional AI model improvement",
        description=(
            "Opt-in use of de-identified workspace patterns to improve future AI workflows."
        ),
        category=ConsentCategory.OPTIONAL_AI,
        revoke_event=REVOKE_AI_EVENT,
        consequence="Workspace data is excluded from all future optional AI improvement runs.",
    ),
}

PURPOSE_VALUES = tuple(item.value for item in ConsentPurpose)


def resolve_purpose(raw: str, *, ai_only: bool = False) -> PurposeSpec:
    normalized = raw.strip().lower()
    if not normalized:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Unknown processing purpose", 422)
    try:
        purpose = ConsentPurpose(normalized)
    except ValueError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Unknown processing purpose", 422) from exc
    spec = PURPOSE_CATALOG[purpose]
    if ai_only and spec.category is not ConsentCategory.OPTIONAL_AI:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Purpose is not an optional AI processing consent",
            422,
        )
    return spec


EXACT_AUTHORIZED_CONSENT_ROLES = frozenset({"owner", "admin", "user", "USER"})


def is_authorized_consent_role(role: str) -> bool:
    cleaned = role.strip()
    if cleaned == "ADMIN":
        return False
    return cleaned in EXACT_AUTHORIZED_CONSENT_ROLES
