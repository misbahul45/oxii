from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ApprovalStatusLiteral = Literal[
    "pending", "approved", "rejected", "revision_requested", "canceled", "expired"
]
ApprovalDecisionLiteral = Literal["approved", "rejected", "revision_requested", "canceled"]
RiskLevelLiteral = Literal["low", "medium", "high", "critical"]
CurrencyLiteral = Literal["IDR", "USD"]


class DecideApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: uuid.UUID
    decision: Literal["approved", "rejected"]
    expected_version: int = Field(ge=1)
    payload_version: int = Field(ge=1)
    payload_hash: str = Field(min_length=64, max_length=64)
    policy_version: str = Field(min_length=1, max_length=64)
    reason: str | None = Field(default=None, max_length=500)


class RequestRevisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    payload_version: int = Field(ge=1)
    payload_hash: str = Field(min_length=64, max_length=64)
    reason: str = Field(min_length=3, max_length=500)


class ApprovalRequestData(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    action_type: str
    title: str
    summary: str
    risk_level: RiskLevelLiteral
    estimated_cost_amount: Decimal
    currency: CurrencyLiteral
    evidence: dict[str, Any]
    payload: dict[str, Any]
    payload_version: int
    payload_hash: str
    policy_version: str
    status: ApprovalStatusLiteral
    version: int
    proposed_by: str
    expires_at: datetime
    reauth_required: bool
    last_decision_id: uuid.UUID | None
    last_reason: str | None
    created_at: datetime
    updated_at: datetime


class ApprovalDecisionData(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    approval_request_id: uuid.UUID
    decided_by_user_id: uuid.UUID | None
    decision: ApprovalDecisionLiteral
    payload_version: int
    payload_hash: str
    policy_version: str
    request_version: int
    reason: str | None
    reauthenticated_at: datetime | None
    event_name: str
    correlation_id: str
    outcome_status: str
    decided_at: datetime
    proposal_title: str | None = None
    proposal_summary: str | None = None


class ApprovalListData(BaseModel):
    tenant_id: uuid.UUID
    items: list[ApprovalRequestData]
    recent_decisions: list[ApprovalDecisionData]
    total: int
    pending_count: int
    limit: int
    offset: int


class ApprovalMutationData(BaseModel):
    request: ApprovalRequestData
    decision: ApprovalDecisionData
    status: ApprovalStatusLiteral
    event_name: str
    correlation_id: str
    replayed: bool = False


class ApprovalLookupData(BaseModel):
    found: bool
    decision: ApprovalDecisionData | None


class ApprovalListResponse(BaseModel):
    data: ApprovalListData
    request_id: str


class ApprovalMutationResponse(BaseModel):
    data: ApprovalMutationData
    request_id: str


class ApprovalLookupResponse(BaseModel):
    data: ApprovalLookupData
    request_id: str
