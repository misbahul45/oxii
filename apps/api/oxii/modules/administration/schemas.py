from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from oxii.modules.administration.domain import AdjustmentTarget

MAX_REASON_LENGTH = 500


class ReviewAccessRequestBody(BaseModel):
    grant_id: Annotated[str, Field(min_length=1, max_length=64)]
    reason: Annotated[str, Field(min_length=1, max_length=MAX_REASON_LENGTH)]
    expires_at: datetime


class NewAccessRequestBody(BaseModel):
    tenant_id: Annotated[str, Field(min_length=1, max_length=64)]
    subject_user_id: Annotated[str, Field(min_length=1, max_length=64)]
    ticket_id: Annotated[str, Field(min_length=1, max_length=64)]
    reason: Annotated[str, Field(min_length=1, max_length=MAX_REASON_LENGTH)]


class AccessReviewData(BaseModel):
    request_id: str
    grant_id: str
    status: Literal["reviewed"]
    grant_status: str
    reason: str
    expires_at: datetime
    event: str
    replayed: bool = False


class NewAccessRequestData(BaseModel):
    grant_id: str
    request_id: str
    status: str
    owner_approved: bool
    replayed: bool = False


class GrantListItem(BaseModel):
    grant_id: str
    request_id: str
    tenant_id: str
    support_actor_id: str | None
    subject_user_id: str
    scope: dict[str, Any]
    reason: str
    status: str
    owner_approved: bool
    expires_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class GrantListData(BaseModel):
    items: list[GrantListItem]
    total: int


class RevokeGrantBody(BaseModel):
    request_id: Annotated[str, Field(min_length=1, max_length=64)]


class RevokeGrantData(BaseModel):
    grant_id: str
    status: Literal["revoked"]
    revoked_at: datetime
    event: str
    replayed: bool = False


class AccountListItem(BaseModel):
    user_id: str
    email: str
    role: str
    status: str
    tenant_slug: str
    email_verified_at: datetime | None
    created_at: datetime


class AccountListData(BaseModel):
    items: list[AccountListItem]
    total: int


class AccountMutationBody(BaseModel):
    reason: Annotated[str, Field(min_length=1, max_length=MAX_REASON_LENGTH)]


class AccountMutationData(BaseModel):
    user_id: str
    status: str
    sessions_revoked: int
    event: str
    replayed: bool = False


class AdjustmentBody(BaseModel):
    target_type: AdjustmentTarget
    target_id: Annotated[str, Field(min_length=1, max_length=64)]
    field: Literal["status", "period_end"]
    expected_before: Annotated[str, Field(min_length=1, max_length=500)]
    new_value: Annotated[str, Field(min_length=1, max_length=500)]
    reason: Annotated[str, Field(min_length=1, max_length=MAX_REASON_LENGTH)]


class AdjustmentData(BaseModel):
    action_id: str
    target_type: str
    target_id: str
    field: str
    before: str
    after: str
    reason: str
    actor_user_id: str
    event: str
    replayed: bool = False


class AdjustmentListItem(BaseModel):
    action_id: str
    target_type: str
    target_id: str | None
    reason: str
    actor_user_id: str
    details: dict[str, Any] | None
    occurred_at: datetime


class AdjustmentListData(BaseModel):
    items: list[AdjustmentListItem]
    total: int


class AdminActionListItem(BaseModel):
    action_id: str
    action: str
    target_type: str
    target_id: str | None
    reason: str
    actor_user_id: str
    request_id: str
    details: dict[str, Any] | None
    occurred_at: datetime


class AdminActionListData(BaseModel):
    items: list[AdminActionListItem]
    total: int
