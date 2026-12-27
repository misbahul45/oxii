from __future__ import annotations

import re
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if len(normalized) > 320 or not _EMAIL_PATTERN.match(normalized):
            raise ValueError("email must be a valid email address")
        return normalized


class PublicUser(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    role: str


class LoginData(BaseModel):
    token: str
    user: PublicUser


class LoginResponse(BaseModel):
    data: LoginData
    request_id: str


class MeResponse(BaseModel):
    data: PublicUser
    request_id: str
