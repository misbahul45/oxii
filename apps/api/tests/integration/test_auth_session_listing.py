from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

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
from oxii.core.security import create_session_token

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_sessions_"


@dataclass
class SessionsEnv:
    client: TestClient
    engine: sa.Engine

    def execute(self, sql: str, **params: Any) -> None:
        with self.engine.begin() as connection:
            connection.execute(sa.text(sql), params)


@pytest.fixture
def sessions_env() -> Iterator[SessionsEnv]:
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
            yield SessionsEnv(client=client, engine=probe)
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


@dataclass(frozen=True)
class Account:
    tenant_id: UUID
    user_id: UUID
    email: str


def _create_account(env: SessionsEnv, *, label: str) -> Account:
    tenant_id = uuid4()
    user_id = uuid4()
    email = f"{label}-{uuid4().hex}@example.test"
    env.execute(
        "INSERT INTO tenants (id, name, slug, status) VALUES (:id, :name, :slug, 'active')",
        id=tenant_id,
        name=f"Workspace {label}",
        slug=f"ws-{uuid4().hex[:16]}",
    )
    env.execute(
        """
        INSERT INTO users (id, tenant_id, email, password_hash, role, status, email_verified_at)
        VALUES (:id, :tenant_id, :email, :password_hash, 'owner', 'active', now())
        """,
        id=user_id,
        tenant_id=tenant_id,
        email=email,
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHQ$" + "0" * 43,
    )
    return Account(tenant_id=tenant_id, user_id=user_id, email=email)


def _create_session(
    env: SessionsEnv,
    *,
    account: Account,
    tenant_id: UUID | None = None,
    created_at: datetime | None = None,
    expires_at: datetime | None = None,
    revoked_at: datetime | None = None,
) -> UUID:
    session_id = uuid4()
    created = created_at or datetime.now(UTC) - timedelta(minutes=10)
    env.execute(
        """
        INSERT INTO auth_sessions (id, tenant_id, user_id, created_at, expires_at, revoked_at)
        VALUES (:id, :tenant_id, :user_id, :created_at, :expires_at, :revoked_at)
        """,
        id=session_id,
        tenant_id=tenant_id or account.tenant_id,
        user_id=account.user_id,
        created_at=created,
        expires_at=expires_at or created + timedelta(hours=8),
        revoked_at=revoked_at,
    )
    return session_id


def _bearer(account: Account, session_id: UUID) -> dict[str, str]:
    token = create_session_token(
        user_id=account.user_id,
        tenant_id=account.tenant_id,
        email=account.email,
        role="owner",
        secret=get_settings().session_secret_value,
        ttl_seconds=3600,
        session_id=session_id,
    )
    return {"authorization": f"Bearer {token}"}


def _listed_ids(payload: dict[str, Any]) -> list[str]:
    return [session["id"] for session in payload["data"]["sessions"]]


def test_lists_only_the_callers_live_sessions(sessions_env: SessionsEnv) -> None:
    owner = _create_account(sessions_env, label="owner")
    current = _create_session(sessions_env, account=owner)
    second = _create_session(
        sessions_env,
        account=owner,
        created_at=datetime.now(UTC) - timedelta(minutes=30),
    )
    revoked = _create_session(
        sessions_env,
        account=owner,
        revoked_at=datetime.now(UTC) - timedelta(minutes=5),
    )
    expired = _create_session(
        sessions_env,
        account=owner,
        created_at=datetime.now(UTC) - timedelta(hours=9),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
    )

    response = sessions_env.client.get("/api/v1/auth/sessions", headers=_bearer(owner, current))

    assert response.status_code == 200, response.text
    payload = response.json()
    assert _listed_ids(payload) == [str(current), str(second)]
    assert [session["current"] for session in payload["data"]["sessions"]] == [True, False]
    assert str(revoked) not in _listed_ids(payload)
    assert str(expired) not in _listed_ids(payload)
    assert set(payload["data"]["sessions"][0]) == {"id", "created_at", "expires_at", "current"}
    assert response.headers["cache-control"] == "no-store"


def test_never_lists_sessions_from_another_tenant_or_user(sessions_env: SessionsEnv) -> None:
    owner = _create_account(sessions_env, label="owner")
    other_owner = _create_account(sessions_env, label="other")
    current = _create_session(sessions_env, account=owner)
    cross_tenant = _create_session(sessions_env, account=owner, tenant_id=other_owner.tenant_id)
    cross_user = _create_session(sessions_env, account=other_owner)

    response = sessions_env.client.get("/api/v1/auth/sessions", headers=_bearer(owner, current))

    assert response.status_code == 200, response.text
    listed = _listed_ids(response.json())
    assert listed == [str(current)]
    assert str(cross_tenant) not in listed
    assert str(cross_user) not in listed


def test_rejects_a_revoked_or_foreign_session_token(sessions_env: SessionsEnv) -> None:
    owner = _create_account(sessions_env, label="owner")
    other_owner = _create_account(sessions_env, label="other")
    revoked = _create_session(
        sessions_env,
        account=owner,
        revoked_at=datetime.now(UTC) - timedelta(minutes=1),
    )
    foreign = _create_session(sessions_env, account=other_owner)

    revoked_response = sessions_env.client.get(
        "/api/v1/auth/sessions", headers=_bearer(owner, revoked)
    )
    foreign_response = sessions_env.client.get(
        "/api/v1/auth/sessions", headers=_bearer(owner, foreign)
    )
    anonymous = sessions_env.client.get("/api/v1/auth/sessions")

    assert revoked_response.status_code == 401
    assert foreign_response.status_code == 401
    assert anonymous.status_code == 401
    assert "sessions" not in revoked_response.text
    assert "sessions" not in foreign_response.text


def test_revoking_an_unlisted_session_removes_it_from_the_list(sessions_env: SessionsEnv) -> None:
    owner = _create_account(sessions_env, label="owner")
    current = _create_session(sessions_env, account=owner)
    target = _create_session(sessions_env, account=owner)
    headers = {**_bearer(owner, current), "Idempotency-Key": f"key-{uuid4().hex}"}

    revoked_response = sessions_env.client.post(
        "/api/v1/auth/sessions/revoke", json={"session_id": str(target)}, headers=headers
    )
    listed = sessions_env.client.get("/api/v1/auth/sessions", headers=_bearer(owner, current))

    assert revoked_response.status_code == 200, revoked_response.text
    assert _listed_ids(listed.json()) == [str(current)]
