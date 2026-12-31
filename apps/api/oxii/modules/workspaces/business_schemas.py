from __future__ import annotations

import re
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from oxii.modules.workspaces.schemas import Currency, NonEmptyText, Timezone

OnboardingStatus = Literal["NOT_STARTED", "IN_PROGRESS", "CONFIRMED"]
BusinessStatus = Literal["PROVISIONING", "ACTIVE", "SUSPENDED", "CLOSED"]
OwnershipStatus = Literal["verified", "quarantined"]
ConflictType = Literal[
    "multi_business_owner",
    "multi_owner_tenant",
    "former_staff_unpromoted",
    "ambiguous_ownership",
]
ConflictStatus = Literal["quarantined", "resolved"]
_REVENUE_PATTERN = re.compile(r"^\d+(?:\.\d{1,2})?$")


def normalize_revenue_string(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("target_monthly_revenue must be a decimal string")
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 64 or not _REVENUE_PATTERN.match(cleaned):
        raise ValueError("target_monthly_revenue must be a non-negative decimal string")
    try:
        parsed = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("target_monthly_revenue must be a valid decimal string") from exc
    if not parsed.is_finite() or parsed < 0:
        raise ValueError("target_monthly_revenue must be a non-negative decimal string")
    return cleaned


def normalize_optional_text(max_length: int) -> Any:
    def validator(value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("value must be a string")
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > max_length:
            raise ValueError(f"value must be at most {max_length} characters")
        return cleaned

    return validator


def normalize_category(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("business_category must be a string")
    cleaned = value.strip()
    if not 1 <= len(cleaned) <= 120:
        raise ValueError("business_category must be between 1 and 120 characters")
    return cleaned


RevenueString = Annotated[str | None, BeforeValidator(normalize_revenue_string)]
OptionalLocation = Annotated[str | None, BeforeValidator(normalize_optional_text(200))]
OptionalDescription = Annotated[str | None, BeforeValidator(normalize_optional_text(500))]
BusinessCategory = Annotated[str, BeforeValidator(normalize_category)]


class BusinessProvisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_name: NonEmptyText | None = None
    business_category: BusinessCategory = "retail"
    timezone: Timezone = "Asia/Jakarta"
    currency: Currency = "IDR"


class BusinessProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    business_name: NonEmptyText | None = None
    business_category: BusinessCategory | None = None
    location: OptionalLocation = None
    description: OptionalDescription = None
    target_monthly_revenue: RevenueString = None
    currency: Currency | None = None
    timezone: Timezone | None = None
    confirm: bool = True


class IsolationAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool = False


class BusinessProfileDetails(BaseModel):
    location: str | None
    description: str | None
    target_monthly_revenue: str | None


class BusinessProfileData(BaseModel):
    business_id: uuid.UUID
    owner_user_id: uuid.UUID
    business_name: str
    business_category: str
    details: BusinessProfileDetails
    onboarding_status: OnboardingStatus
    status: BusinessStatus
    ownership_status: OwnershipStatus
    currency: Currency
    timezone: str
    version: int
    created_at: datetime
    updated_at: datetime


class BusinessProvisionData(BaseModel):
    business_id: uuid.UUID
    owner_user_id: uuid.UUID
    ownership_status: OwnershipStatus
    onboarding_status: OnboardingStatus
    status: BusinessStatus
    created: bool
    profile: BusinessProfileData


class OwnershipConflictItem(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    conflict_type: ConflictType
    candidate_tenant_ids: list[str]
    details: dict[str, Any]
    status: ConflictStatus
    detected_at: datetime
    resolved_at: datetime | None


class IsolationStatusData(BaseModel):
    user_id: uuid.UUID
    business_id: uuid.UUID | None
    ownership_status: Literal["verified", "quarantined", "unprovisioned"]
    rls_tables_active: int
    historical_orders_count: int
    historical_transactions_count: int
    conflicts: list[OwnershipConflictItem]
    checked_at: datetime


class BusinessProvisionResponse(BaseModel):
    data: BusinessProvisionData
    request_id: str


class BusinessProfileResponse(BaseModel):
    data: BusinessProfileData
    request_id: str


class IsolationStatusResponse(BaseModel):
    data: IsolationStatusData
    request_id: str
