from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

NotificationStatusLiteral = Literal["unread", "read"]
NotificationPriorityLiteral = Literal["low", "normal", "high", "critical"]


class MarkNotificationReadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    notification_id: uuid.UUID
    expected_version: int = Field(ge=1)


class NotificationPreferenceItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=1, max_length=48)
    channel: str = Field(min_length=1, max_length=32)
    enabled: bool


class UpdateNotificationPreferencesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preferences: list[NotificationPreferenceItemInput] = Field(min_length=1, max_length=20)
    expected_version: int | None = Field(default=None, ge=1)


class NotificationItemData(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    category: str
    channel: str
    priority: NotificationPriorityLiteral
    title: str
    body: str
    action_url: str | None
    status: NotificationStatusLiteral
    read_at: datetime | None
    version: int
    created_at: datetime


class NotificationListData(BaseModel):
    tenant_id: uuid.UUID
    items: list[NotificationItemData]
    total: int
    unread_count: int
    limit: int
    offset: int


class NotificationReadData(BaseModel):
    notification: NotificationItemData
    unread_count: int
    status: NotificationStatusLiteral
    event_name: str
    correlation_id: str
    changed: bool
    replayed: bool = False


class NotificationPreferenceItemData(BaseModel):
    category: str
    channel: str
    enabled: bool
    version: int
    updated_at: datetime | None


class NotificationPreferencesData(BaseModel):
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    version: int
    items: list[NotificationPreferenceItemData]
    available_channels: list[str]
    event_name: str | None = None
    correlation_id: str | None = None
    replayed: bool = False


class NotificationRequestLookupData(BaseModel):
    found: bool
    notification: NotificationItemData | None


class NotificationListResponse(BaseModel):
    data: NotificationListData
    request_id: str


class NotificationReadResponse(BaseModel):
    data: NotificationReadData
    request_id: str


class NotificationPreferencesResponse(BaseModel):
    data: NotificationPreferencesData
    request_id: str


class NotificationRequestLookupResponse(BaseModel):
    data: NotificationRequestLookupData
    request_id: str
