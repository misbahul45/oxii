from __future__ import annotations

import re
import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128


def normalize_email(value: str) -> str:
    normalized = value.strip().lower()
    if len(normalized) > 320 or not _EMAIL_PATTERN.match(normalized):
        raise ValueError("email must be a valid email address")
    return normalized


def normalize_token(value: str) -> str:
    normalized = value.strip()
    if not 16 <= len(normalized) <= 256:
        raise ValueError("token must be a single-use authentication token")
    return normalized


Email = Annotated[str, Field(min_length=3, max_length=320), AfterValidator(normalize_email)]
AuthToken = Annotated[str, AfterValidator(normalize_token)]
NewPassword = Annotated[str, Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)]


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: str = Field(min_length=1, max_length=256)


class PublicUser(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    role: str


class LoginData(BaseModel):
    token: str
    session_id: uuid.UUID
    user: PublicUser


class LoginResponse(BaseModel):
    data: LoginData
    request_id: str


class MeResponse(BaseModel):
    data: PublicUser
    request_id: str


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: NewPassword


class RegistrationData(BaseModel):
    status: Literal["pending_verification", "registration_accepted"]


class RegistrationResponse(BaseModel):
    data: RegistrationData
    request_id: str


class EmailVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: AuthToken


class EmailVerifyData(BaseModel):
    status: Literal["active"]


class EmailVerifyResponse(BaseModel):
    data: EmailVerifyData
    request_id: str


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email


class PasswordResetData(BaseModel):
    status: Literal["reset_requested"]


class PasswordResetResponse(BaseModel):
    data: PasswordResetData
    request_id: str


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: AuthToken
    password: NewPassword


class PasswordResetConfirmData(BaseModel):
    status: Literal["password_reset"]


class PasswordResetConfirmResponse(BaseModel):
    data: PasswordResetConfirmData
    request_id: str


class SessionRevokeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID


class SessionRevokeData(BaseModel):
    session_id: uuid.UUID
    revoked: Literal[True]


class SessionRevokeResponse(BaseModel):
    data: SessionRevokeData
    request_id: str


class AccountDeactivateData(BaseModel):
    status: Literal["deactivated"]
    retention_days: int


class AccountDeactivateResponse(BaseModel):
    data: AccountDeactivateData
    request_id: str


class AuthMaintenanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=50, ge=1, le=200)


class AuthMaintenanceData(BaseModel):
    delivered: int
    pruned: dict[str, int]


class AuthMaintenanceResponse(BaseModel):
    data: AuthMaintenanceData
    request_id: str
