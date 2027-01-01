from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from oxii.modules.workspaces.business_schemas import (
    BusinessCategory,
    BusinessProfileData,
    normalize_revenue_string,
)
from oxii.modules.workspaces.schemas import NonEmptyText


def normalize_required_revenue(value: object) -> str:
    normalized = normalize_revenue_string(value)
    if normalized is None:
        raise ValueError("target_monthly_revenue is required")
    return normalized


RequiredRevenue = Annotated[str, BeforeValidator(normalize_required_revenue)]
OnboardingResultStatus = Literal["draft", "confirmed"]


class OnboardingConfirmationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    business_category: BusinessCategory
    target_monthly_revenue: RequiredRevenue


class OnboardingProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    business_name: NonEmptyText
    business_category: BusinessCategory
    location: NonEmptyText
    target_monthly_revenue: RequiredRevenue


class OnboardingData(BaseModel):
    status: OnboardingResultStatus
    profile: BusinessProfileData


class OnboardingResponse(BaseModel):
    data: OnboardingData
    request_id: str
