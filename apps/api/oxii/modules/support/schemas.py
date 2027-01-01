from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from oxii.modules.support.domain import (
    MAX_ATTACHMENT_CONTENT_LENGTH,
    MAX_ATTACHMENT_NAME_LENGTH,
    MAX_ATTACHMENTS,
    MAX_DESCRIPTION_LENGTH,
    MAX_MESSAGE_LENGTH,
    MAX_SUBJECT_LENGTH,
    SupportCategory,
)


class AttachmentInput(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=MAX_ATTACHMENT_NAME_LENGTH)]
    content: Annotated[str, Field(min_length=1, max_length=MAX_ATTACHMENT_CONTENT_LENGTH)]


class OpenSupportRequestBody(BaseModel):
    incident_code: Annotated[str, Field(min_length=4, max_length=64)]
    category: SupportCategory
    subject: Annotated[str, Field(min_length=1, max_length=MAX_SUBJECT_LENGTH)]
    description: Annotated[str, Field(min_length=1, max_length=MAX_DESCRIPTION_LENGTH)]
    attachments: list[AttachmentInput] = Field(default_factory=list, max_length=MAX_ATTACHMENTS)
    support_access_reason: Annotated[str | None, Field(default=None, max_length=500)] = None


class SupportRequestData(BaseModel):
    request_id: str
    ticket_id: str
    tracking_number: str
    incident_code: str
    category: str
    status: str
    subject: str
    version: int
    opened_at: datetime | None
    created_at: datetime
    event: str
    replayed: bool = False


class SupportRequestListItem(BaseModel):
    request_id: str
    ticket_id: str
    tracking_number: str
    incident_code: str
    category: str
    status: str
    subject: str
    version: int
    opened_at: datetime | None
    created_at: datetime
    message_count: int
    redacted: bool


class SupportRequestListData(BaseModel):
    items: list[SupportRequestListItem]
    total: int


class SupportMessageData(BaseModel):
    message_id: str
    author_role: Literal["USER", "ADMIN"]
    author_user_id: str
    body: str
    attachments: list[str]
    created_at: datetime


class SupportTicketDetailData(BaseModel):
    request_id: str
    ticket_id: str
    tracking_number: str
    incident_code: str
    category: str
    status: str
    subject: str
    description: str
    redacted_summary: str | None
    version: int
    opened_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    messages: list[SupportMessageData]


class RedactTicketBody(BaseModel):
    targets: list[Literal["description", "attachments"]] = Field(
        default=["description", "attachments"], min_length=1
    )
    redacted_summary: Annotated[str, Field(min_length=1, max_length=MAX_DESCRIPTION_LENGTH)]


class RedactionData(BaseModel):
    ticket_id: str
    status: str
    version: int
    redacted_summary: str
    targets: list[str]
    event: str
    replayed: bool = False


class AccessRequestBody(BaseModel):
    ticket_id: str
    reason: Annotated[str, Field(min_length=1, max_length=500)]


class AccessRequestData(BaseModel):
    grant_id: str
    request_id: str
    ticket_id: str
    status: str
    reason: str
    owner_approved: bool
    event: str
    replayed: bool = False


class TicketReplyBody(BaseModel):
    body: Annotated[str, Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)]
    attachments: list[AttachmentInput] = Field(default_factory=list, max_length=MAX_ATTACHMENTS)


class TicketReplyData(BaseModel):
    ticket_id: str
    message_id: str
    author_role: str
    status: str
    version: int
    event: str
    replayed: bool = False


class AdminTicketListItem(BaseModel):
    request_id: str
    ticket_id: str
    tracking_number: str
    incident_code: str
    tenant_id: str
    category: str
    status: str
    subject: str
    opened_at: datetime | None
    message_count: int


class AdminTicketListData(BaseModel):
    items: list[AdminTicketListItem]
    total: int


class AdminTicketDetailData(SupportTicketDetailData):
    tenant_id: str
    requester_user_id: str


class Envelope[T](BaseModel):
    data: T
    request_id: str
