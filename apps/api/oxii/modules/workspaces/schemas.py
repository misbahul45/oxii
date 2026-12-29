from __future__ import annotations

import re
import uuid
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

_SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?$")

Currency = Literal["IDR"]


def normalize_slug(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("slug must be a string")
    normalized = value.strip().lower()
    if not 3 <= len(normalized) <= 63 or not _SLUG_PATTERN.match(normalized):
        raise ValueError("slug must be 3 to 63 lowercase alphanumeric characters or hyphens")
    return normalized


def normalize_timezone(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("timezone must be a string")
    normalized = value.strip()
    if not normalized or len(normalized) > 64:
        raise ValueError("timezone must be a valid IANA timezone")
    try:
        ZoneInfo(normalized)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("timezone must be a valid IANA timezone") from exc
    return normalized


def normalize_text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("value must be a string")
    normalized = value.strip()
    if not 1 <= len(normalized) <= 200:
        raise ValueError("value must be between 1 and 200 characters")
    return normalized


Slug = Annotated[str, BeforeValidator(normalize_slug)]
Timezone = Annotated[str, BeforeValidator(normalize_timezone)]
NonEmptyText = Annotated[str, BeforeValidator(normalize_text)]


class WorkspaceSelectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: Slug
    expected_version: int | None = Field(default=None, ge=1)


class WorkspaceSwitchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: Slug | None = None
    expected_version: int | None = Field(default=None, ge=1)


class WorkspaceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonEmptyText
    slug: Slug
    currency: Currency = "IDR"
    timezone: Timezone = "Asia/Jakarta"
    business_hours: dict[str, Any] = Field(default_factory=dict)


class WorkspaceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)
    name: NonEmptyText | None = None
    currency: Currency | None = None
    timezone: Timezone | None = None
    business_hours: dict[str, Any] | None = None


class BranchCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonEmptyText
    code: NonEmptyText


class BranchUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonEmptyText | None = None
    code: NonEmptyText | None = None


class OwnershipTransferRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_owner_user_id: uuid.UUID
    expected_version: int = Field(ge=1)


class WorkspaceArchiveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(ge=1)


class BranchSummary(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    code: str


class BranchResponse(BaseModel):
    data: BranchSummary
    request_id: str


class WorkspaceSummary(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    status: str
    version: int
    membership_role: str
    membership_status: str


class WorkspaceDetail(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    slug: str
    workspace_slug: str
    status: str
    version: int
    membership_role: str
    membership_status: str
    currency: Currency
    timezone: str
    business_hours: dict[str, Any]
    branches: list[BranchSummary]


class WorkspaceDetailResponse(BaseModel):
    data: WorkspaceDetail
    request_id: str


class WorkspaceListData(BaseModel):
    items: list[WorkspaceSummary]
    total: int
    limit: int
    offset: int


class WorkspaceListResponse(BaseModel):
    data: WorkspaceListData
    request_id: str


class WorkspaceMemberSummary(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    role: str
    status: str
    user_status: str


class WorkspaceMemberListData(BaseModel):
    items: list[WorkspaceMemberSummary]
    total: int
    limit: int
    offset: int


class WorkspaceMemberListResponse(BaseModel):
    data: WorkspaceMemberListData
    request_id: str


class WorkspaceSessionData(BaseModel):
    status: Literal["active"]
    event_type: Literal["workspace.active.v1", "workspace.switched.v1"]
    token: str
    session_id: uuid.UUID
    workspace: WorkspaceDetail


class WorkspaceSessionResponse(BaseModel):
    data: WorkspaceSessionData
    request_id: str


class OwnershipTransferData(BaseModel):
    workspace_id: uuid.UUID
    previous_owner_user_id: uuid.UUID
    new_owner_user_id: uuid.UUID
    version: int


class OwnershipTransferResponse(BaseModel):
    data: OwnershipTransferData
    request_id: str


class WorkspaceArchiveData(BaseModel):
    workspace_id: uuid.UUID
    status: Literal["archived"]
    revoked_sessions: int
    version: int


class WorkspaceArchiveResponse(BaseModel):
    data: WorkspaceArchiveData
    request_id: str
