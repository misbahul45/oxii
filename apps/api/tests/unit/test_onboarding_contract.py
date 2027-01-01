from __future__ import annotations

import pytest
from pydantic import ValidationError

from oxii.modules.onboarding.schemas import (
    OnboardingConfirmationRequest,
    OnboardingProfileRequest,
)


def test_confirmation_normalizes_valid_category_and_revenue() -> None:
    request = OnboardingConfirmationRequest.model_validate(
        {
            "expected_version": 2,
            "business_category": "  food_beverage  ",
            "target_monthly_revenue": "  75000000.50  ",
        }
    )

    assert request.expected_version == 2
    assert request.business_category == "food_beverage"
    assert request.target_monthly_revenue == "75000000.50"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"expected_version": 0, "business_category": "retail", "target_monthly_revenue": "1"},
        {"expected_version": 1, "target_monthly_revenue": "1"},
        {"expected_version": 1, "business_category": "retail"},
        {
            "expected_version": 1,
            "business_category": "retail",
            "target_monthly_revenue": "",
        },
        {
            "expected_version": 1,
            "business_category": "retail",
            "target_monthly_revenue": "-0.01",
        },
        {
            "expected_version": 1,
            "business_category": "retail",
            "target_monthly_revenue": "1e5",
        },
        {
            "expected_version": 1,
            "business_category": "retail",
            "target_monthly_revenue": 1000,
        },
    ],
)
def test_confirmation_rejects_invalid_payloads(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        OnboardingConfirmationRequest.model_validate(payload)


def test_manual_profile_normalizes_all_required_fields() -> None:
    request = OnboardingProfileRequest.model_validate(
        {
            "expected_version": 1,
            "business_name": "  Toko Maju  ",
            "business_category": "  retail  ",
            "location": "  Bandung  ",
            "target_monthly_revenue": "  50000000  ",
        }
    )

    assert request.business_name == "Toko Maju"
    assert request.business_category == "retail"
    assert request.location == "Bandung"
    assert request.target_monthly_revenue == "50000000"


@pytest.mark.parametrize(
    "payload",
    [
        {
            "expected_version": 1,
            "business_name": "Toko Maju",
            "business_category": "retail",
            "location": "   ",
            "target_monthly_revenue": "50000000",
        },
        {
            "expected_version": 1,
            "business_name": "Toko Maju",
            "business_category": "retail",
            "target_monthly_revenue": "50000000",
        },
        {
            "expected_version": 1,
            "business_name": " ",
            "business_category": "retail",
            "location": "Bandung",
            "target_monthly_revenue": "50000000",
        },
        {
            "expected_version": 1,
            "business_name": "Toko Maju",
            "business_category": "retail",
            "location": "Bandung",
            "target_monthly_revenue": "-1",
        },
        {
            "expected_version": 1,
            "business_name": "Toko Maju",
            "business_category": "retail",
            "location": "x" * 201,
            "target_monthly_revenue": "50000000",
        },
    ],
)
def test_manual_profile_rejects_invalid_payloads(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        OnboardingProfileRequest.model_validate(payload)


@pytest.mark.parametrize("request_class", [OnboardingConfirmationRequest, OnboardingProfileRequest])
@pytest.mark.parametrize("field", ["tenant_id", "business_id", "owner_user_id", "role"])
def test_onboarding_requests_reject_client_scoped_identity(
    request_class: type[OnboardingConfirmationRequest] | type[OnboardingProfileRequest],
    field: str,
) -> None:
    payload: dict[str, object] = {
        "expected_version": 1,
        "business_name": "Toko Maju",
        "business_category": "retail",
        "location": "Bandung",
        "target_monthly_revenue": "50000000",
        field: "spoofed",
    }

    with pytest.raises(ValidationError):
        request_class.model_validate(payload)
