from __future__ import annotations

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, field_serializer


class SessionSummary(BaseModel):
    id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    current: bool

    @field_serializer("created_at", "expires_at")
    def _serialize_timestamp(self, value: datetime) -> str:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class SessionListData(BaseModel):
    sessions: list[SessionSummary]


class SessionListResponse(BaseModel):
    data: SessionListData
    request_id: str
