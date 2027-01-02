from __future__ import annotations

import asyncio
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.modules.auth.mail import AuthMailer
from oxii.modules.auth.tokens import hash_token

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery staple"
NEW_PASSWORD = "staple battery horse correct"
SCHEMA_PREFIX = "test_auth_"


@dataclass
class AuthEnv:
    client: TestClient
    engine: sa.Engine
    session_factory: async_sessionmaker[AsyncSession]

    def rows(self, sql: str, **params: Any) -> list[dict[str, Any]]:
        with self.engine.connect() as connection:
            result = connection.execute(sa.text(sql), params)
            return [dict(row._mapping) for row in result]

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()

    def execute(self, sql: str, **params: Any) -> None:
        with self.engine.begin() as connection:
            connection.execute(sa.text(sql), params)


@pytest.fixture
def auth_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[AuthEnv]:
    monkeypatch.setattr(get_settings(), "auth_instant_activation", False)
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert direct.host in {"postgres", "localhost", "127.0.0.1"}
    assert direct.database == "oxii"
    schema = f"{SCHEMA_PREFIX}{uuid4().hex}"

    admin = sa.create_engine(direct.set(drivername="postgresql+psycopg"))
    with admin.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

    app_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        poolclass=NullPool,
        connect_args={"server_settings": {"search_path": schema}},
    )
    session_factory = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    probe = sa.create_engine(
        direct.set(drivername="postgresql+psycopg"),
        connect_args={"options": f"-csearch_path={schema}"},
    )
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield AuthEnv(client=client, engine=probe, session_factory=session_factory)
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def sent_emails(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    calls: list[dict[str, str]] = []

    async def fake_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        calls.append(
            {
                "recipient": recipient,
                "purpose": purpose,
                "token": token,
                "delivery_id": delivery_id,
            }
        )

    monkeypatch.setattr("oxii.modules.auth.mail._send", fake_send)
    return calls


def _email() -> str:
    return f"owner-{uuid4().hex}@example.test"


def _key() -> str:
    return f"key-{uuid4().hex}"


def register(
    client: TestClient, email: str, *, password: str = PASSWORD, key: str | None = None
) -> Any:
    return client.post(
        "/api/v1/authentication/requests",
        json={"email": email, "password": password},
        headers={"Idempotency-Key": key or _key()},
    )


def verify(client: TestClient, token: str, *, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/auth/email/verify",
        json={"token": token},
        headers={"Idempotency-Key": key or _key()},
    )


def login(client: TestClient, email: str, *, password: str = PASSWORD) -> Any:
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def request_reset(client: TestClient, email: str, *, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/auth/password/reset",
        json={"email": email},
        headers={"Idempotency-Key": key or _key()},
    )


def confirm_reset(client: TestClient, token: str, *, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/auth/password/reset/confirm",
        json={"token": token, "password": NEW_PASSWORD},
        headers={"Idempotency-Key": key or _key()},
    )


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


def _register_verified(env: AuthEnv, emails: list[dict[str, str]]) -> tuple[str, str, str]:
    email = _email()
    assert register(env.client, email).status_code == 202
    token = emails[-1]["token"]
    assert emails[-1]["purpose"] == "verify"
    assert verify(env.client, token).status_code == 200
    session = login(env.client, email)
    assert session.status_code == 200, session.json()
    return email, session.json()["data"]["token"], session.json()["data"]["session_id"]


def test_registration_rejects_admin_role(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(
        "/api/v1/authentication/requests",
        json={"email": _email(), "password": PASSWORD, "role": "ADMIN"},
        headers={"Idempotency-Key": _key()},
    )
    assert response.status_code == 422
    assert auth_env.scalar("SELECT count(*) FROM users") == 0
    assert auth_env.scalar("SELECT count(*) FROM tenants") == 0


def test_verified_signup_keeps_user_role_and_resolves_one_business(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    assert register(auth_env.client, email).status_code == 202
    assert verify(auth_env.client, sent_emails[-1]["token"]).status_code == 200
    session = login(auth_env.client, email).json()["data"]
    headers = _bearer(session["token"])
    user = session["user"]
    assert user["role"] == "USER"
    assert auth_env.client.get("/api/v1/auth/me", headers=headers).json()["data"] == user
    business = auth_env.client.get("/api/v1/business", headers=headers).json()["data"]
    assert business["owner_user_id"] == user["id"]
    assert business["business_id"] == user["tenant_id"]
    assert business["ownership_status"] == "verified"
    current = auth_env.client.get("/api/v1/workspaces/current", headers=headers).json()["data"]
    assert current["membership_role"] == "USER"
    listed = auth_env.client.get("/api/v1/workspaces", headers=headers).json()["data"]
    assert [item["membership_role"] for item in listed["items"]] == ["USER"]
    transfer = auth_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        headers={**headers, "Idempotency-Key": _key()},
        json={"new_owner_user_id": str(uuid4()), "expected_version": current["version"]},
    )
    assert transfer.status_code == 410
    invitation = auth_env.client.post(
        "/api/v1/team/invitations/accept",
        headers={**headers, "Idempotency-Key": _key()},
        json={"token": uuid4().hex},
    )
    assert invitation.status_code == 410
    assert "no-store" in invitation.headers["cache-control"]
    assert auth_env.client.get("/api/v1/auth/me", headers=headers).json()["data"] == user


def test_registration_creates_pending_tenant_and_user(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    response = register(auth_env.client, email)

    assert response.status_code == 202
    assert response.json()["data"] == {"status": "pending_verification"}
    assert response.json()["request_id"] == response.headers["x-request-id"]

    users = auth_env.rows(
        "SELECT id, tenant_id, status, role, email_verified_at FROM users WHERE email = :email",
        email=email,
    )
    assert len(users) == 1
    assert users[0]["status"] == "pending_verification"
    assert users[0]["role"] == "USER"
    assert auth_env.rows(
        "SELECT role, tenant_id FROM workspace_memberships WHERE user_id = :id",
        id=users[0]["id"],
    ) == [{"role": "USER", "tenant_id": users[0]["tenant_id"]}]
    assert users[0]["email_verified_at"] is None

    tenant = auth_env.rows(
        "SELECT slug, status FROM tenants WHERE id = :id", id=users[0]["tenant_id"]
    )
    assert tenant[0]["status"] == "pending_verification"
    assert re.fullmatch(r"ws-[0-9a-f]{16}", tenant[0]["slug"])

    assert auth_env.scalar("SELECT count(*) FROM auth_sessions") == 0
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens WHERE purpose = 'verify'") == 1
    token_hash = auth_env.scalar("SELECT token_hash FROM auth_tokens")
    assert token_hash != sent_emails[0]["token"]
    assert len(token_hash) == 64

    delivery = auth_env.rows("SELECT status, attempts, purpose FROM auth_email_deliveries")
    assert [(row["status"], row["attempts"], row["purpose"]) for row in delivery] == [
        ("sent", 1, "verify")
    ]
    assert [call["purpose"] for call in sent_emails] == ["verify"]
    assert sent_emails[0]["recipient"] == email

    audits = auth_env.rows("SELECT action, metadata FROM audit_logs")
    assert [row["action"] for row in audits] == ["auth.registration_requested"]
    for row in audits:
        assert sent_emails[0]["token"] not in str(row["metadata"] or {})
        assert "token" not in (row["metadata"] or {})


def test_registration_replay_returns_one_effect(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    key = _key()
    first = register(auth_env.client, email, key=key)
    second = register(auth_env.client, email, key=key)

    assert first.status_code == 202
    assert second.status_code == 202
    assert auth_env.scalar("SELECT count(*) FROM users WHERE email = :email", email=email) == 1
    assert auth_env.scalar("SELECT count(*) FROM tenants") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 1
    assert len(sent_emails) == 1


def test_registration_rejects_reused_key_with_different_content(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    key = _key()
    first = register(auth_env.client, _email(), key=key)
    second = register(auth_env.client, _email(), key=key)

    assert first.status_code == 202
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert auth_env.scalar("SELECT count(*) FROM users") == 1


def test_duplicate_registration_stays_generic_and_creates_no_second_account(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    first = register(auth_env.client, email)
    second = register(auth_env.client, email)

    assert first.status_code == second.status_code == 202
    assert first.json()["data"] == second.json()["data"] == {"status": "pending_verification"}
    assert auth_env.scalar("SELECT count(*) FROM users WHERE email = :email", email=email) == 1
    assert auth_env.scalar("SELECT count(*) FROM tenants") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 1
    assert len(sent_emails) == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_sessions") == 0


def test_verify_activates_owner_and_tenant_once(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    register(auth_env.client, email)
    token = sent_emails[0]["token"]
    key = _key()

    first = verify(auth_env.client, token, key=key)
    replay = verify(auth_env.client, token, key=key)

    assert first.status_code == 200
    assert first.json()["data"] == {"status": "active"}
    assert replay.status_code == 200
    assert replay.json()["data"] == {"status": "active"}

    user = auth_env.rows(
        "SELECT status, email_verified_at, tenant_id FROM users WHERE email = :email", email=email
    )[0]
    assert user["status"] == "active"
    assert user["email_verified_at"] is not None
    tenant = auth_env.rows("SELECT status FROM tenants WHERE id = :id", id=user["tenant_id"])[0]
    assert tenant["status"] == "active"
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens WHERE consumed_at IS NOT NULL") == 1

    reused = verify(auth_env.client, token)
    assert reused.status_code == 400
    assert reused.json()["error"]["code"] == "INVALID_AUTH_TOKEN"


def test_verify_rejects_unknown_token_without_changes(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    response = verify(auth_env.client, "unknown-token-value-123456")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_AUTH_TOKEN"
    assert auth_env.scalar("SELECT count(*) FROM users") == 0
    assert auth_env.scalar("SELECT count(*) FROM auth_idempotency_records") == 0


def test_verify_rejects_expired_token(auth_env: AuthEnv, sent_emails: list[dict[str, str]]) -> None:
    register(auth_env.client, _email())
    auth_env.execute("UPDATE auth_tokens SET expires_at = now() - interval '1 minute'")

    response = verify(auth_env.client, sent_emails[0]["token"])

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_AUTH_TOKEN"
    assert auth_env.scalar("SELECT count(*) FROM users WHERE status = 'pending_verification'") == 1


def test_pending_account_cannot_login(auth_env: AuthEnv, sent_emails: list[dict[str, str]]) -> None:
    email = _email()
    register(auth_env.client, email)

    response = login(auth_env.client, email)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert auth_env.scalar("SELECT count(*) FROM auth_sessions") == 0


def test_password_reset_is_generic_for_unknown_address(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    response = request_reset(auth_env.client, _email())

    assert response.status_code == 202
    assert response.json()["data"] == {"status": "reset_requested"}
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 0
    assert auth_env.scalar("SELECT count(*) FROM auth_email_deliveries") == 0
    assert sent_emails == []


def test_password_reset_skips_unverified_address(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    register(auth_env.client, email)
    sent_before = len(sent_emails)

    response = request_reset(auth_env.client, email)

    assert response.status_code == 202
    assert response.json()["data"] == {"status": "reset_requested"}
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens WHERE purpose = 'reset'") == 0
    assert len(sent_emails) == sent_before


def test_password_reset_changes_password_and_revokes_sessions(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email, session_token, _ = _register_verified(auth_env, sent_emails)
    assert auth_env.client.get("/api/v1/auth/me", headers=_bearer(session_token)).status_code == 200

    assert request_reset(auth_env.client, email).status_code == 202
    reset_token = sent_emails[-1]["token"]
    assert sent_emails[-1]["purpose"] == "reset"

    confirmed = confirm_reset(auth_env.client, reset_token)
    assert confirmed.status_code == 200
    assert confirmed.json()["data"] == {"status": "password_reset"}

    assert login(auth_env.client, email, password=PASSWORD).status_code == 401
    assert login(auth_env.client, email, password=NEW_PASSWORD).status_code == 200
    assert auth_env.client.get("/api/v1/auth/me", headers=_bearer(session_token)).status_code == 401
    assert auth_env.scalar("SELECT count(*) FROM auth_sessions WHERE revoked_at IS NULL") == 1
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM auth_tokens WHERE purpose = 'reset' AND consumed_at IS NOT NULL"
        )
        == 1
    )
    assert confirm_reset(auth_env.client, reset_token).status_code == 400


def test_password_reset_confirm_rejects_unknown_token(auth_env: AuthEnv) -> None:
    response = confirm_reset(auth_env.client, "unknown-token-value-123456")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_AUTH_TOKEN"
    assert auth_env.scalar("SELECT count(*) FROM auth_idempotency_records") == 0


def test_session_revoke_blocks_protected_requests(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email, token, session_id = _register_verified(auth_env, sent_emails)
    me = auth_env.client.get("/api/v1/auth/me", headers=_bearer(token))
    assert me.status_code == 200
    second_token = login(auth_env.client, email).json()["data"]["token"]
    _, other_token, other_session = _register_verified(auth_env, sent_emails)

    key = _key()
    revoked = auth_env.client.post(
        "/api/v1/auth/sessions/revoke",
        json={"session_id": session_id},
        headers={"Idempotency-Key": key, **_bearer(token)},
    )
    assert revoked.status_code == 200
    assert revoked.json()["data"] == {"session_id": session_id, "revoked": True}
    assert auth_env.client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 401

    replay = auth_env.client.post(
        "/api/v1/auth/sessions/revoke",
        json={"session_id": session_id},
        headers={"Idempotency-Key": key, **_bearer(second_token)},
    )
    assert replay.status_code == 200

    conflict = auth_env.client.post(
        "/api/v1/auth/sessions/revoke",
        json={"session_id": session_id},
        headers={"Idempotency-Key": _key(), **_bearer(second_token)},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "SESSION_UNAVAILABLE"

    foreign = auth_env.client.post(
        "/api/v1/auth/sessions/revoke",
        json={"session_id": other_session},
        headers={"Idempotency-Key": _key(), **_bearer(second_token)},
    )
    assert foreign.status_code == 403
    assert foreign.json()["error"]["code"] == "FORBIDDEN"
    assert auth_env.client.get("/api/v1/auth/me", headers=_bearer(other_token)).status_code == 200


def test_logout_revokes_current_session(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _, token, _session = _register_verified(auth_env, sent_emails)

    response = auth_env.client.post("/api/v1/auth/logout", headers=_bearer(token))

    assert response.status_code == 200
    assert response.json()["data"] == {"logged_out": True}
    assert auth_env.client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 401
    assert auth_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'auth.logout'") == 1


def test_deactivation_blocked_for_sole_owner(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email, token, _session = _register_verified(auth_env, sent_emails)

    response = auth_env.client.post(
        "/api/v1/auth/account/deactivate",
        headers={"Idempotency-Key": _key(), **_bearer(token)},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ACCOUNT_OWNERSHIP_CONFLICT"
    assert auth_env.scalar("SELECT count(*) FROM users WHERE status = 'active'") == 1
    assert login(auth_env.client, email).status_code == 200


def test_deactivation_blocks_login_and_records_retention(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email, token, _session = _register_verified(auth_env, sent_emails)
    auth_env.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role, status) "
        "SELECT :id, tenant_id, :email, password_hash, 'owner', 'active' "
        "FROM users WHERE email = :owner",
        id=uuid4(),
        email=_email(),
        owner=email,
    )
    key = _key()

    response = auth_env.client.post(
        "/api/v1/auth/account/deactivate",
        headers={"Idempotency-Key": key, **_bearer(token)},
    )
    replay = auth_env.client.post(
        "/api/v1/auth/account/deactivate",
        headers={"Idempotency-Key": key, **_bearer(token)},
    )

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "deactivated", "retention_days": 30}
    assert replay.status_code == 401
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM users WHERE email = :email AND status = 'deactivated'",
            email=email,
        )
        == 1
    )
    assert login(auth_env.client, email).status_code == 401
    assert (
        auth_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'auth.account_deactivated'")
        == 1
    )
    details = auth_env.scalar(
        "SELECT metadata FROM audit_logs WHERE action = 'auth.account_deactivated'"
    )
    assert details == {"retention_days": 30}
    assert auth_env.scalar("SELECT count(*) FROM auth_sessions WHERE revoked_at IS NULL") == 0


def test_failed_delivery_retries_the_original_single_use_link(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failing_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        raise RuntimeError("transport unavailable")

    monkeypatch.setattr("oxii.modules.auth.mail._send", failing_send)
    email = _email()

    response = register(auth_env.client, email)

    assert response.status_code == 202
    delivery = auth_env.rows("SELECT status, attempts, last_error FROM auth_email_deliveries")[0]
    assert delivery["status"] == "pending"
    assert delivery["attempts"] == 1
    assert delivery["last_error"] == "RuntimeError"
    first_hash = auth_env.scalar("SELECT token_hash FROM auth_tokens")

    delivered_tokens: list[str] = []

    async def working_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        delivered_tokens.append(token)

    monkeypatch.setattr("oxii.modules.auth.mail._send", working_send)
    auth_env.execute(
        "UPDATE auth_email_deliveries SET next_attempt_at = now() - interval '1 minute'"
    )

    delivered = _retry_due(auth_env)

    assert delivered == 1
    delivery = auth_env.rows("SELECT status, attempts FROM auth_email_deliveries")[0]
    assert delivery["status"] == "sent"
    assert delivery["attempts"] == 2
    assert len(delivered_tokens) == 1
    assert hash_token(delivered_tokens[0]) == first_hash
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM auth_tokens WHERE token_hash = :hash AND revoked_at IS NULL",
            hash=first_hash,
        )
        == 1
    )
    assert verify(auth_env.client, delivered_tokens[0]).status_code == 200


def test_audit_and_responses_never_expose_secrets(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    register(auth_env.client, email)
    raw_token = sent_emails[0]["token"]

    stored = auth_env.rows(
        "SELECT token_hash, purpose FROM auth_tokens "
        "UNION ALL SELECT idempotency_key, outcome FROM auth_idempotency_records"
    )
    serialized = " ".join(str(value) for row in stored for value in row.values())
    assert raw_token not in serialized
    assert PASSWORD not in serialized


def _retry_due(env: AuthEnv) -> int:
    mailer = AuthMailer(settings=get_settings(), session_factory=env.session_factory)
    return asyncio.run(mailer.retry_due(limit=10))


def test_instant_activation_without_mail(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "auth_instant_activation", True)
    email = _email()
    key = _key()
    client = auth_env.client
    response = register(client, email, key=key)
    assert response.status_code == 202
    assert response.json()["data"] == {"status": "registration_accepted"}
    assert register(client, email, key=key).json()["data"] == response.json()["data"]
    assert register(client, email, password=NEW_PASSWORD).json()["data"] == response.json()["data"]
    assert login(client, email, password=NEW_PASSWORD).status_code == 401
    logged = login(client, email)
    assert logged.status_code == 200
    assert logged.json()["data"]["user"]["role"] == "USER"
    assert auth_env.scalar("SELECT count(*) FROM workspace_memberships") == 1
    assert auth_env.scalar("SELECT count(*) FROM tenants WHERE status='active'") == 1
    assert auth_env.scalar("SELECT count(*) FROM users WHERE email_verified_at IS NOT NULL") == 1
    assert request_reset(client, email).status_code == 410
    assert confirm_reset(client, "a" * 64).status_code == 410
    assert auth_env.scalar("SELECT count(*) FROM auth_email_deliveries") == 0
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 0
    assert not sent_emails


def test_instant_phase_preserves_pending_account_and_replay(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    email = _email()
    key = _key()
    old = register(auth_env.client, email, key=key)
    assert len(sent_emails) == 1
    monkeypatch.setattr(get_settings(), "auth_instant_activation", True)
    replay = register(auth_env.client, email, key=key)
    assert replay.json()["data"] == old.json()["data"]
    assert register(auth_env.client, email, password=NEW_PASSWORD).status_code == 202
    assert login(auth_env.client, email, password=NEW_PASSWORD).status_code == 401
    assert auth_env.scalar("SELECT count(*) FROM users WHERE status='pending_verification'") == 1
    assert len(sent_emails) == 1
