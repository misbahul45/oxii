from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from oxii.core.errors import AppError, ErrorCode
from oxii.modules.settings_security.domain import (
    AUTHORIZED_CONSENT_ROLES,
    DEFAULT_POLICY_VERSION,
    PURPOSE_CATALOG,
    PURPOSE_VALUES,
    REVOKE_AI_EVENT,
    REVOKE_OPTIONAL_EVENT,
    ConsentCategory,
    ConsentPurpose,
    is_authorized_consent_role,
    resolve_purpose,
)
from oxii.modules.settings_security.schemas import (
    GrantConsentRequest,
    RevokeAiConsentRequest,
    RevokeConsentRequest,
)
from oxii.modules.settings_security.service import (
    normalize_idempotency_key,
    normalize_policy_version,
    normalize_reason,
    request_hash,
)


def test_purpose_catalog_contains_all_five_purposes_across_both_categories() -> None:
    expected = {
        ConsentPurpose.OPTIONAL_ANALYTICS,
        ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        ConsentPurpose.OPTIONAL_MARKETING_INSIGHTS,
        ConsentPurpose.OPTIONAL_AI_PROCESSING,
        ConsentPurpose.OPTIONAL_AI_TRAINING,
    }
    assert set(PURPOSE_CATALOG.keys()) == expected
    assert len(PURPOSE_CATALOG) == 5
    assert set(PURPOSE_VALUES) == {item.value for item in expected}
    assert DEFAULT_POLICY_VERSION == "2026-01"
    assert frozenset({"owner", "admin", "user"}) == AUTHORIZED_CONSENT_ROLES

    optional_processing = [
        spec
        for spec in PURPOSE_CATALOG.values()
        if spec.category is ConsentCategory.OPTIONAL_PROCESSING
    ]
    optional_ai = [
        spec for spec in PURPOSE_CATALOG.values() if spec.category is ConsentCategory.OPTIONAL_AI
    ]
    assert {spec.purpose for spec in optional_processing} == {
        ConsentPurpose.OPTIONAL_ANALYTICS,
        ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        ConsentPurpose.OPTIONAL_MARKETING_INSIGHTS,
    }
    assert {spec.purpose for spec in optional_ai} == {
        ConsentPurpose.OPTIONAL_AI_PROCESSING,
        ConsentPurpose.OPTIONAL_AI_TRAINING,
    }
    assert all(spec.revoke_event == REVOKE_OPTIONAL_EVENT for spec in optional_processing)
    assert all(spec.revoke_event == REVOKE_AI_EVENT for spec in optional_ai)
    for spec in PURPOSE_CATALOG.values():
        assert spec.label.strip()
        assert spec.description.strip()
        assert spec.consequence.strip()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("optional_analytics", ConsentPurpose.OPTIONAL_ANALYTICS),
        ("  OPTIONAL_Analytics  ", ConsentPurpose.OPTIONAL_ANALYTICS),
        ("optional_product_telemetry", ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY),
        ("\tOptional_Marketing_Insights\n", ConsentPurpose.OPTIONAL_MARKETING_INSIGHTS),
        ("optional_ai_processing", ConsentPurpose.OPTIONAL_AI_PROCESSING),
        ("  OPTIONAL_AI_TRAINING ", ConsentPurpose.OPTIONAL_AI_TRAINING),
    ],
)
def test_resolve_purpose_accepts_and_normalizes_known_purposes(
    raw: str, expected: ConsentPurpose
) -> None:
    spec = resolve_purpose(raw)
    assert spec.purpose is expected
    assert spec is PURPOSE_CATALOG[expected]


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "\t\n",
        "\u00a0",
        "\u2003\u3000",
        "\u00a0\t\n\u200b",
        "unknown_purpose",
        "core_billing",
        "../ai",
        "\x00",
        "optional_analytics\x00",
        "optional_analytics' OR 1=1",
        "optional_analytics; DROP TABLE consent_states;--",
        "<script>alert(1)</script>",
    ],
)
def test_resolve_purpose_rejects_empty_and_unknown_purposes(raw: str) -> None:
    with pytest.raises(AppError) as exc_info:
        resolve_purpose(raw)
    assert exc_info.value.code is ErrorCode.VALIDATION_ERROR
    assert exc_info.value.status_code == 422
    assert exc_info.value.message == "Unknown processing purpose"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("\u00a0optional_analytics\u00a0", ConsentPurpose.OPTIONAL_ANALYTICS),
        ("\u2003optional_ai_processing\u3000", ConsentPurpose.OPTIONAL_AI_PROCESSING),
    ],
)
def test_resolve_purpose_normalizes_unicode_whitespace(raw: str, expected: ConsentPurpose) -> None:
    spec = resolve_purpose(raw)
    assert spec.purpose is expected


@pytest.mark.parametrize(
    "raw",
    [
        "optional_analytics",
        "optional_product_telemetry",
        "optional_marketing_insights",
        "  OPTIONAL_ANALYTICS ",
    ],
)
def test_resolve_purpose_ai_only_rejects_non_ai_purposes(raw: str) -> None:
    with pytest.raises(AppError) as exc_info:
        resolve_purpose(raw, ai_only=True)
    assert exc_info.value.code is ErrorCode.VALIDATION_ERROR
    assert exc_info.value.status_code == 422
    assert exc_info.value.message == "Purpose is not an optional AI processing consent"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("optional_ai_processing", ConsentPurpose.OPTIONAL_AI_PROCESSING),
        ("  OPTIONAL_AI_PROCESSING  ", ConsentPurpose.OPTIONAL_AI_PROCESSING),
        ("optional_ai_training", ConsentPurpose.OPTIONAL_AI_TRAINING),
        ("\tOptional_Ai_Training\n", ConsentPurpose.OPTIONAL_AI_TRAINING),
    ],
)
def test_resolve_purpose_ai_only_accepts_ai_purposes(raw: str, expected: ConsentPurpose) -> None:
    spec = resolve_purpose(raw, ai_only=True)
    assert spec.purpose is expected
    assert spec.category is ConsentCategory.OPTIONAL_AI


@pytest.mark.parametrize(
    "role",
    [
        "USER",
        "user",
        "owner",
        "admin",
        " owner ",
        " admin ",
        " USER ",
        "\u00a0user\u00a0",
    ],
)
def test_is_authorized_consent_role_accepts_owner_admin_and_user(role: str) -> None:
    assert is_authorized_consent_role(role) is True


@pytest.mark.parametrize(
    "role",
    [
        "ADMIN",
        " ADMIN ",
        "\tADMIN\n",
        "\u00a0ADMIN\u00a0",
        "Admin",
        "\tAdMiN\n",
        "Owner",
        "OWNER",
        "member",
        "staff",
        "viewer",
        "",
        "   ",
        "\u00a0\u2003",
        "editor",
        "owner_readonly",
        "superadmin",
        "owner\x00",
        "admin' OR '1'='1",
        "<script>alert(1)</script>",
    ],
)
def test_is_authorized_consent_role_rejects_non_privileged_and_platform_admin(role: str) -> None:
    assert is_authorized_consent_role(role) is False


def test_normalize_idempotency_key_trims_and_enforces_bounds() -> None:
    assert normalize_idempotency_key("  key-abc-123  ") == "key-abc-123"
    max_key = "k" * 128
    assert normalize_idempotency_key(f" {max_key} ") == max_key

    for invalid in ("", "   ", "\n\t", "k" * 129):
        with pytest.raises(AppError) as exc_info:
            normalize_idempotency_key(invalid)
        assert exc_info.value.code is ErrorCode.VALIDATION_ERROR
        assert exc_info.value.status_code == 422


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, None),
        ("", None),
        ("   \t\n  ", None),
        ("  Revoked by owner  ", "Revoked by owner"),
        ("Compliance review", "Compliance review"),
    ],
)
def test_normalize_reason(raw: str | None, expected: str | None) -> None:
    assert normalize_reason(raw) == expected


def test_normalize_policy_version_trims_and_enforces_bounds() -> None:
    assert normalize_policy_version("  2026-01  ") == "2026-01"
    max_version = "v" * 32
    assert normalize_policy_version(f" {max_version} ") == max_version

    for invalid in ("", "   ", "\t", "v" * 33):
        with pytest.raises(AppError) as exc_info:
            normalize_policy_version(invalid)
        assert exc_info.value.code is ErrorCode.VALIDATION_ERROR
        assert exc_info.value.status_code == 422


def test_request_hash_is_deterministic_sensitive_and_excludes_correlation_id() -> None:
    baseline_args = (
        "consent_revoke_optional",
        "optional_analytics",
        "revoked",
        1,
        "2026-01",
        "annual audit",
    )
    first = request_hash(*baseline_args)
    second = request_hash(*baseline_args)
    assert first == second
    assert len(first) == 64
    int(first, 16)

    mutations = [
        ("consent_revoke_ai", "optional_analytics", "revoked", 1, "2026-01", "annual audit"),
        (
            "consent_revoke_optional",
            "optional_ai_processing",
            "revoked",
            1,
            "2026-01",
            "annual audit",
        ),
        ("consent_revoke_optional", "optional_analytics", "granted", 1, "2026-01", "annual audit"),
        ("consent_revoke_optional", "optional_analytics", "revoked", 2, "2026-01", "annual audit"),
        ("consent_revoke_optional", "optional_analytics", "revoked", 1, "2026-02", "annual audit"),
        ("consent_revoke_optional", "optional_analytics", "revoked", 1, "2026-01", "other note"),
        ("consent_revoke_optional", "optional_analytics", "revoked", 1, "2026-01", None),
    ]
    digests = {first}
    for mutated in mutations:
        digest = request_hash(*mutated)
        assert digest not in digests
        digests.add(digest)

    first_with_reason_none = request_hash(
        "consent_revoke_optional",
        "optional_analytics",
        "revoked",
        1,
        "2026-01",
        normalize_reason(None),
    )
    second_with_reason_spaces = request_hash(
        "consent_revoke_optional",
        "optional_analytics",
        "revoked",
        1,
        "2026-01",
        normalize_reason("   \t"),
    )
    assert first_with_reason_none == second_with_reason_spaces
    assert request_hash(*baseline_args) == request_hash(*baseline_args)
    assert "correlation_id" not in RevokeConsentRequest.model_fields
    assert "correlation_id" not in RevokeAiConsentRequest.model_fields
    assert "correlation_id" not in GrantConsentRequest.model_fields


def test_pydantic_request_schemas_enforce_bounds_and_extra_forbid() -> None:
    valid_revoke = RevokeConsentRequest(
        purpose="p" * 64,
        expected_version=1,
        policy_version="v" * 32,
        reason="r" * 500,
    )
    assert valid_revoke.expected_version == 1

    valid_ai = RevokeAiConsentRequest(expected_version=1)
    assert valid_ai.purpose == "optional_ai_processing"
    assert valid_ai.policy_version == DEFAULT_POLICY_VERSION

    valid_grant = GrantConsentRequest(expected_version=2, reason="r" * 500)
    assert valid_grant.policy_version == DEFAULT_POLICY_VERSION

    invalid_cases: list[tuple[type[BaseModel], dict[str, object]]] = [
        (RevokeConsentRequest, {"purpose": "", "expected_version": 1}),
        (RevokeConsentRequest, {"purpose": "p" * 65, "expected_version": 1}),
        (RevokeConsentRequest, {"purpose": "optional_analytics", "expected_version": 0}),
        (RevokeConsentRequest, {"purpose": "optional_analytics", "expected_version": -1}),
        (
            RevokeConsentRequest,
            {"purpose": "optional_analytics", "expected_version": 1, "policy_version": "v" * 33},
        ),
        (
            RevokeConsentRequest,
            {"purpose": "optional_analytics", "expected_version": 1, "reason": "r" * 501},
        ),
        (
            RevokeConsentRequest,
            {"purpose": "optional_analytics", "expected_version": 1, "extra": True},
        ),
        (RevokeAiConsentRequest, {"purpose": "", "expected_version": 1}),
        (RevokeAiConsentRequest, {"purpose": "p" * 65, "expected_version": 1}),
        (RevokeAiConsentRequest, {"expected_version": 0}),
        (RevokeAiConsentRequest, {"expected_version": -2}),
        (RevokeAiConsentRequest, {"expected_version": 1, "policy_version": "v" * 33}),
        (RevokeAiConsentRequest, {"expected_version": 1, "reason": "r" * 501}),
        (RevokeAiConsentRequest, {"expected_version": 1, "correlation_id": "forged"}),
        (GrantConsentRequest, {"expected_version": 0}),
        (GrantConsentRequest, {"expected_version": -3}),
        (GrantConsentRequest, {"expected_version": 1, "policy_version": "v" * 33}),
        (GrantConsentRequest, {"expected_version": 1, "reason": "r" * 501}),
        (GrantConsentRequest, {"expected_version": 1, "purpose": "optional_analytics"}),
    ]
    for model_cls, payload in invalid_cases:
        with pytest.raises(ValidationError):
            model_cls.model_validate(payload)
