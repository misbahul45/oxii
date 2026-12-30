from __future__ import annotations

import hashlib
import hmac
import secrets


def generate_invite_token() -> str:
    return secrets.token_urlsafe(32)


def hash_invite_token(raw_token: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_invite_token(raw_token: str, expected_hash: str, secret: str) -> bool:
    if not raw_token or not expected_hash or not secret:
        return False
    computed = hash_invite_token(raw_token, secret)
    return hmac.compare_digest(computed, expected_hash)
