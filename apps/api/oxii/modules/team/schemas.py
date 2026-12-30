from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

from oxii.modules.team.rbac import ALL_PERMISSIONS_SET

InvitableRole = Literal["admin", "manager", "staff", "approver", "viewer"]
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("email must be a string")
    normalized = value.strip().lower()
    if len(normalized) > 320 or not _EMAIL_PATTERN.match(normalized):
        raise ValueError("email must be a valid email address")
    return normalized


def normalize_token(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("token must be a string")
    normalized = value.strip()
    if not 16 <= len(normalized) <= 256:
        raise ValueError("token must be between 16 and 256 characters")
    return normalized


NormalizedEmail = Annotated[str, BeforeValidator(normalize_email)]
NonEmptyToken = Annotated[str, BeforeValidator(normalize_token)]


class TeamInviteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    role: InvitableRole
    expires_in_hours: int = Field(default=72, ge=1, le=336)
    reason: str | None = Field(default=None, max_length=500)


class TeamInvitationRevokeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=500)


class TeamInvitationTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: NonEmptyToken


class TeamRoleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: InvitableRole
    expected_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=500)


class TeamMemberRemoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    reassign_to_user_id: uuid.UUID | None = None
    reason: str | None = Field(default=None, max_length=500)


class TeamPermissionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: InvitableRole
    permission: str
    granted: bool

    @field_validator("permission")
    @classmethod
    def _validate_permission(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in ALL_PERMISSIONS_SET:
            raise ValueError(f"Unsupported permission: {cleaned}")
        if cleaned == "team:manage_permissions":
            raise ValueError("team:manage_permissions is reserved exclusively for workspace owners")
        return cleaned


class TeamInvitationSummary(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    role: str
    permissions: list[str]
    status: str
    version: int
    invited_by_user_id: uuid.UUID
    expires_at: datetime
    accepted_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime


class TeamInviteData(BaseModel):
    status: Literal["invited"]
    invitation: TeamInvitationSummary
    event_type: Literal["team.invited.v1"]
    invite_token: str | None = None


class TeamInviteResponse(BaseModel):
    data: TeamInviteData
    request_id: str


class TeamInvitationListData(BaseModel):
    items: list[TeamInvitationSummary]
    total: int
    limit: int
    offset: int


class TeamInvitationListResponse(BaseModel):
    data: TeamInvitationListData
    request_id: str


class TeamInvitationDecisionData(BaseModel):
    status: Literal["accepted", "rejected", "revoked"]
    invitation: TeamInvitationSummary
    membership_id: uuid.UUID | None = None
    event_type: str


class TeamInvitationDecisionResponse(BaseModel):
    data: TeamInvitationDecisionData
    request_id: str


class TeamMemberSummary(BaseModel):
    member_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    role: str
    status: str
    effective_permissions: list[str]
    active_jobs_count: int
    created_at: datetime


class TeamMemberListData(BaseModel):
    items: list[TeamMemberSummary]
    total: int
    limit: int
    offset: int


class TeamMemberListResponse(BaseModel):
    data: TeamMemberListData
    request_id: str


class TeamMemberRemoveData(BaseModel):
    member_id: uuid.UUID
    user_id: uuid.UUID
    status: Literal["revoked"]
    reassigned_jobs_count: int
    revoked_sessions_count: int
    version: int
    event_type: Literal["team.member_removed.v1"]


class TeamMemberRemoveResponse(BaseModel):
    data: TeamMemberRemoveData
    request_id: str


class TeamRoleUpdateData(BaseModel):
    member_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    effective_permissions: list[str]
    version: int
    event_type: Literal["team.role_updated.v1"]


class TeamRoleUpdateResponse(BaseModel):
    data: TeamRoleUpdateData
    request_id: str


class TeamPermissionOverrideSummary(BaseModel):
    role: str
    permission: str
    granted: bool
    version: int
    updated_at: datetime


class TeamPermissionsData(BaseModel):
    defaults: dict[str, list[str]]
    overrides: list[TeamPermissionOverrideSummary]
    effective: dict[str, list[str]]


class TeamPermissionsResponse(BaseModel):
    data: TeamPermissionsData
    request_id: str


class TeamActivityItem(BaseModel):
    id: uuid.UUID
    action: str
    resource_type: str
    resource_id: str | None = None
    actor_user_id: uuid.UUID | None = None
    details: dict[str, Any] | None = None
    created_at: datetime


class TeamActivityListData(BaseModel):
    items: list[TeamActivityItem]
    total: int
    limit: int
    offset: int


class TeamActivityListResponse(BaseModel):
    data: TeamActivityListData
    request_id: str
