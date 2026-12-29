"""Single-use token and fingerprint helpers.

Raw tokens never touch durable storage or logs. A token's material is derived
from the session secret, its identifier and its purpose, so a durable retry can
re-derive the exact same link while storage keeps only the SHA-256 digest.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import uuid
from typing import Final, Literal

from oxii.core.errors import AppError, ErrorCode

Purpose = Literal["verify", "reset"]

VERIFY_PURPOSE: Final[Purpose] = "verify"
RESET_PURPOSE: Final[Purpose] = "reset"

FINGERPRINT_SEPARATOR: Final[str] = "\x1f"
DERIVATION_CONTEXT: Final[str] = "oxii.auth.token.v1"


def derive_token(*, secret: str, token_id: uuid.UUID, purpose: Purpose) -> str:
    message = FINGERPRINT_SEPARATOR.join((DERIVATION_CONTEXT, purpose, str(token_id)))
    digest = hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.strip().encode("utf-8")).hexdigest()


def fingerprint(*parts: str) -> str:
    """Hash already-normalized request parts into a stable comparison digest."""
    joined = FINGERPRINT_SEPARATOR.join(parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def secret_fingerprint(*parts: str, secret: str) -> str:
    """Keyed digest so idempotency records never hold reversible request data."""
    joined = FINGERPRINT_SEPARATOR.join(parts)
    return hmac.new(secret.encode("utf-8"), joined.encode("utf-8"), hashlib.sha256).hexdigest()


def bucket_key(scope: str, identifier: str) -> str:
    """Return a non-reversible rate-limit bucket name for a caller identifier."""
    digest = hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()
    return f"{scope}:{digest[:40]}"


def require_secret(value: str) -> str:
    if not value:
        raise AppError(
            ErrorCode.AUTH_NOT_CONFIGURED,
            "Authentication is not configured",
            503,
        )
    return value
