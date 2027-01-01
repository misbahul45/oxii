from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import insert

from oxii.core.security import hash_password
from oxii.modules.accounts.models import Tenant, User
from tests.integration.test_auth_lifecycle import (
    PASSWORD,
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    auth_env,
    login,
    sent_emails,
)

__all__ = ["auth_env", "sent_emails"]

PLATFORM_SLUG = "oxii-platform-internal"


def bearer(token: str) -> dict[str, str]:
    return _bearer(token)


def key() -> str:
    return _key()


def register_user(env: AuthEnv, emails: list[dict[str, str]]) -> tuple[str, str, str]:
    return _register_verified(env, emails)


def make_admin(env: AuthEnv, email: str) -> dict[str, str]:
    tenant_id = uuid4()
    with env.engine.begin() as db:
        db.execute(insert(Tenant).values(id=tenant_id, name="Platform", slug=PLATFORM_SLUG))
        db.execute(
            insert(User).values(
                tenant_id=tenant_id,
                email=email,
                role="ADMIN",
                email_verified_at=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
            )
        )
    return bearer(login(env.client, email).json()["data"]["token"])


def make_second_admin(env: AuthEnv, email: str) -> dict[str, str]:
    tenant_id = env.scalar("SELECT tenant_id FROM users WHERE role='ADMIN' LIMIT 1")
    with env.engine.begin() as db:
        db.execute(
            insert(User).values(
                tenant_id=tenant_id,
                email=email,
                role="ADMIN",
                email_verified_at=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
            )
        )
    return bearer(login(env.client, email).json()["data"]["token"])


def headers(
    actor: dict[str, str], *, key: str | None = None, request_id: str | None = None
) -> dict[str, str]:
    result = {**actor}
    if key is not None:
        result["Idempotency-Key"] = key
    if request_id is not None:
        result["x-request-id"] = request_id
    return result


def open_ticket(
    client,
    token: str,
    *,
    incident: str,
    subject: str = "Pesanan terlambat",
    description: str = "Pesanan saya belum sampai",
    attachments: list[dict[str, str]] | None = None,
    support_access_reason: str | None = None,
    key: str | None = None,
) -> object:
    body: dict[str, object] = {
        "incident_code": incident,
        "category": "other",
        "subject": subject,
        "description": description,
    }
    if attachments:
        body["attachments"] = attachments
    if support_access_reason:
        body["support_access_reason"] = support_access_reason
    return client.post(
        "/api/v1/support/requests",
        json=body,
        headers=headers(bearer(token), key=key or str(uuid4())),
    )


@pytest.fixture
def support_env(auth_env: AuthEnv, sent_emails: list[dict[str, str]]):
    return auth_env


__all__ += [
    "AuthEnv",
    "bearer",
    "headers",
    "key",
    "make_admin",
    "make_second_admin",
    "open_ticket",
    "register_user",
]
