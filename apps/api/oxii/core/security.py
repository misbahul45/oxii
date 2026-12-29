"""Authentication primitives: password hashing, session tokens, service secret."""

from __future__ import annotations

import hmac
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from oxii.core.errors import UnauthorizedError

_password_hash = PasswordHash.recommended()

SESSION_AUDIENCE = "oxii-api"
SESSION_ISSUER = "oxii"
JWT_ALGORITHM = "HS256"

INTERNAL_HEADER_USER_ID = "X-OXII-User-Id"
INTERNAL_HEADER_TENANT_ID = "X-OXII-Tenant-Id"
INTERNAL_HEADER_USER_EMAIL = "X-OXII-User-Email"
INTERNAL_HEADER_USER_ROLE = "X-OXII-User-Role"
DEV_TRANSPORT_HEADER = "X-OXII-Dev-Transport"


@dataclass(frozen=True, slots=True)
class Identity:
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    role: str
    source: str = "service"
    session_id: uuid.UUID | None = None


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:
        return False


def create_session_token(
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    email: str,
    role: str,
    secret: str,
    ttl_seconds: int,
    session_id: uuid.UUID,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "email": email,
        "role": role,
        "iss": SESSION_ISSUER,
        "aud": SESSION_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
        "jti": str(session_id),
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def decode_session_token(token: str, secret: str) -> Identity:
    if not secret:
        raise UnauthorizedError("Session verification is not configured")
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[JWT_ALGORITHM],
            audience=SESSION_AUDIENCE,
            issuer=SESSION_ISSUER,
            options={"require": ["sub", "tid", "exp", "iat", "jti"]},
        )
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired session") from exc
    try:
        return Identity(
            user_id=uuid.UUID(str(payload["sub"])),
            tenant_id=uuid.UUID(str(payload["tid"])),
            email=str(payload.get("email", "")),
            role=str(payload.get("role", "member")),
            source="session",
            session_id=uuid.UUID(str(payload["jti"])),
        )
    except (ValueError, KeyError) as exc:
        raise UnauthorizedError("Malformed session token") from exc


def secrets_equal(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))
