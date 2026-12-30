from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from oxii.modules.settings_security.domain import DEFAULT_POLICY_VERSION

ConsentDecisionLiteral = Literal["granted", "revoked"]
ConsentCategoryLiteral = Literal["optional_processing", "optional_ai"]


class RevokeConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: str = Field(min_length=1, max_length=64)
    expected_version: int = Field(ge=1)
    policy_version: str = Field(default=DEFAULT_POLICY_VERSION, min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class RevokeAiConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: str = Field(default="optional_ai_processing", min_length=1, max_length=64)
    expected_version: int = Field(ge=1)
    policy_version: str = Field(default=DEFAULT_POLICY_VERSION, min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class GrantConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    policy_version: str = Field(default=DEFAULT_POLICY_VERSION, min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class ConsentItemData(BaseModel):
    tenant_id: uuid.UUID
    consent_id: uuid.UUID | None
    purpose: str
    label: str
    description: str
    consequence: str
    category: ConsentCategoryLiteral
    policy_version: str
    decision: ConsentDecisionLiteral
    version: int
    decided_at: datetime | None
    withdrawn_at: datetime | None


class ConsentHistoryItemData(BaseModel):
    consent_id: uuid.UUID
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    purpose: str
    purpose_label: str
    policy_version: str
    decision: ConsentDecisionLiteral
    version: int
    reason: str | None
    event_name: str
    correlation_id: str
    decided_at: datetime
    withdrawn_at: datetime | None


class ConsentOverviewData(BaseModel):
    tenant_id: uuid.UUID
    actor_role: str
    can_manage_consent: bool
    policy_version: str
    items: list[ConsentItemData]
    history: list[ConsentHistoryItemData]


class ConsentMutationData(BaseModel):
    consent_id: uuid.UUID
    tenant_id: uuid.UUID
    purpose: str
    decision: ConsentDecisionLiteral
    policy_version: str
    version: int
    event_name: str
    correlation_id: str
    decided_at: datetime
    withdrawn_at: datetime | None
    replayed: bool = False


class ConsentEnforcementData(BaseModel):
    tenant_id: uuid.UUID
    purpose: str
    decision: ConsentDecisionLiteral
    allowed: bool
    policy_version: str
    version: int
    withdrawn_at: datetime | None


class ConsentRequestLookupData(BaseModel):
    found: bool
    record: ConsentHistoryItemData | None


class ConsentOverviewResponse(BaseModel):
    data: ConsentOverviewData
    request_id: str


class ConsentMutationResponse(BaseModel):
    data: ConsentMutationData
    request_id: str


class ConsentEnforcementResponse(BaseModel):
    data: ConsentEnforcementData
    request_id: str


class ConsentRequestLookupResponse(BaseModel):
    data: ConsentRequestLookupData
    request_id: str
