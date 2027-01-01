from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from oxii.modules.automation_policy.domain import DEFAULT_POLICY_KEY, DEFAULT_POLICY_NAME

PolicyStatusLiteral = Literal["draft", "active", "superseded", "paused"]
CurrencyLiteral = Literal["IDR", "USD"]


class CreatePolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_key: str = Field(default=DEFAULT_POLICY_KEY, min_length=1, max_length=64)
    name: str = Field(default=DEFAULT_POLICY_NAME, min_length=1, max_length=120)
    spending_limit_amount: Decimal
    requires_approval_above: Decimal
    currency: str = Field(default="IDR", min_length=3, max_length=8)
    max_actions_per_day: int = Field(default=20, ge=1, le=10000)
    emergency_stop: bool = False
    activate_immediately: bool = True
    expected_version: int | None = Field(default=None, ge=1)
    reason: str | None = Field(default=None, max_length=500)


class ActivatePolicyRevisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision_id: uuid.UUID
    expected_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=500)


class PolicySummaryData(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    policy_key: str
    name: str
    active_version_id: uuid.UUID | None
    version: int
    created_at: datetime
    updated_at: datetime


class PolicyVersionData(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    policy_id: uuid.UUID
    revision_number: int
    status: PolicyStatusLiteral
    spending_limit_amount: Decimal
    currency: CurrencyLiteral
    requires_approval_above: Decimal
    max_actions_per_day: int
    emergency_stop: bool
    reason: str | None
    event_name: str
    correlation_id: str
    activation_correlation_id: str | None = None
    created_by_user_id: uuid.UUID | None
    activated_by_user_id: uuid.UUID | None
    activated_at: datetime | None
    superseded_at: datetime | None
    created_at: datetime


class AutomationPolicyOverviewData(BaseModel):
    tenant_id: uuid.UUID
    actor_role: str
    can_manage_policy: bool
    policy: PolicySummaryData | None
    active_version: PolicyVersionData | None
    items: list[PolicyVersionData]
    total: int
    limit: int
    offset: int


class PolicyMutationData(BaseModel):
    policy: PolicySummaryData
    revision: PolicyVersionData
    previous_active_version_id: uuid.UUID | None
    event_name: str
    correlation_id: str
    replayed: bool = False


class PolicyRequestLookupData(BaseModel):
    found: bool
    revision: PolicyVersionData | None


class AutomationPolicyOverviewResponse(BaseModel):
    data: AutomationPolicyOverviewData
    request_id: str


class PolicyMutationResponse(BaseModel):
    data: PolicyMutationData
    request_id: str


class PolicyRequestLookupResponse(BaseModel):
    data: PolicyRequestLookupData
    request_id: str
