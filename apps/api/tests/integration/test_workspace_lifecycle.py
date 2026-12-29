from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Iterator
from dataclasses import dataclass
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
from oxii.core.database import tenant_session_scope
from oxii.core.dependencies import get_session_factory
from oxii.core.security import hash_password

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery staple"
SCHEMA_PREFIX = "test_workspace_"

WORKSPACE_DETAIL_KEYS = {
    "id",
    "tenant_id",
    "name",
    "slug",
    "workspace_slug",
    "status",
    "version",
    "membership_role",
    "membership_status",
    "currency",
    "timezone",
    "business_hours",
    "branches",
}

WORKSPACE_SUMMARY_KEYS = {
    "id",
    "name",
    "slug",
    "status",
    "version",
    "membership_role",
    "membership_status",
}


@dataclass
class WorkspaceEnv:
    client: TestClient
    engine: sa.Engine
    session_factory: async_sessionmaker[AsyncSession]
    schema: str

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
def workspace_env() -> Iterator[WorkspaceEnv]:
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
            yield WorkspaceEnv(
                client=client,
                engine=probe,
                session_factory=session_factory,
                schema=schema,
            )
    finally:
        asyncio.run(app_engine.dispose())
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


def _key() -> str:
    return f"wsp-key-{uuid4().hex}"


def _slug(prefix: str = "ws") -> str:
    return f"{prefix}-{uuid4().hex[:10]}"


def _email(prefix: str = "user") -> str:
    return f"{prefix}-{uuid4().hex}@example.test"


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


def _seed_workspace(
    env: WorkspaceEnv,
    *,
    name: str,
    slug: str,
    status: str = "active",
    version: int = 1,
    currency: str = "IDR",
    timezone: str = "Asia/Jakarta",
    business_hours: dict[str, Any] | None = None,
    branch: tuple[str, str] | None = None,
) -> UUID:
    tenant_id = uuid4()
    env.execute(
        "INSERT INTO tenants (id, name, slug, status, version) "
        "VALUES (:id, :name, :slug, :status, :version)",
        id=tenant_id,
        name=name,
        slug=slug,
        status=status,
        version=version,
    )
    env.execute(
        "INSERT INTO business_profiles (id, tenant_id, name, currency) "
        "VALUES (:id, :tenant_id, :name, :currency)",
        id=uuid4(),
        tenant_id=tenant_id,
        name=name,
        currency=currency,
    )
    env.execute(
        "INSERT INTO workspace_settings (id, tenant_id, timezone, business_hours, version) "
        "VALUES (:id, :tenant_id, :timezone, CAST(:business_hours AS jsonb), :version)",
        id=uuid4(),
        tenant_id=tenant_id,
        timezone=timezone,
        business_hours=json.dumps(business_hours or {}),
        version=version,
    )
    if branch is not None:
        env.execute(
            "INSERT INTO branches (id, tenant_id, name, code) "
            "VALUES (:id, :tenant_id, :name, :code)",
            id=uuid4(),
            tenant_id=tenant_id,
            name=branch[0],
            code=branch[1],
        )
    return tenant_id


def _seed_membership(
    env: WorkspaceEnv,
    *,
    tenant_id: UUID,
    user_id: UUID,
    role: str = "owner",
    status: str = "active",
) -> None:
    env.execute(
        "INSERT INTO workspace_memberships (id, tenant_id, user_id, role, status) "
        "VALUES (:id, :tenant_id, :user_id, :role, :status)",
        id=uuid4(),
        tenant_id=tenant_id,
        user_id=user_id,
        role=role,
        status=status,
    )


def _seed_user(
    env: WorkspaceEnv,
    *,
    tenant_id: UUID,
    role: str = "owner",
    status: str = "active",
    email: str | None = None,
) -> tuple[UUID, str]:
    user_id = uuid4()
    user_email = email or _email(role)
    env.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role, status, email_verified_at) "
        "VALUES (:id, :tenant_id, :email, :password_hash, :role, :status, now())",
        id=user_id,
        tenant_id=tenant_id,
        email=user_email,
        password_hash=hash_password(PASSWORD),
        role=role,
        status=status,
    )
    _seed_membership(env, tenant_id=tenant_id, user_id=user_id, role=role, status="active")
    return user_id, user_email


def _login(env: WorkspaceEnv, email: str) -> tuple[str, str]:
    response = env.client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    return data["token"], data["session_id"]


def test_bdd_wsp_001_select_workspace_by_slug_activates_and_isolates(
    workspace_env: WorkspaceEnv,
) -> None:
    slug_a = _slug("toko-alpha")
    slug_b = _slug("toko-beta")
    tenant_a = _seed_workspace(
        workspace_env, name="Toko Alpha", slug=slug_a, branch=("Alpha HQ", "ALP-01")
    )
    tenant_b = _seed_workspace(
        workspace_env, name="Toko Beta", slug=slug_b, branch=("Beta HQ", "BET-01")
    )
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(workspace_env, tenant_id=tenant_b, user_id=user_id, role="owner")
    old_token, old_session_id = _login(workspace_env, email)

    response = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b.upper(), "expected_version": 1},
        headers={**_bearer(old_token), "Idempotency-Key": _key()},
    )

    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    assert data["status"] == "active"
    assert data["event_type"] == "workspace.active.v1"
    workspace = data["workspace"]
    assert set(workspace.keys()) >= WORKSPACE_DETAIL_KEYS
    assert workspace["id"] == str(tenant_b)
    assert workspace["tenant_id"] == str(tenant_b)
    assert workspace["slug"] == slug_b
    assert workspace["workspace_slug"] == slug_b
    assert [branch["code"] for branch in workspace["branches"]] == ["BET-01"]

    new_token = data["token"]
    new_session_id = data["session_id"]
    assert new_token != old_token
    assert new_session_id != old_session_id

    old_row = workspace_env.rows(
        "SELECT revoked_at, revoked_reason FROM auth_sessions WHERE id = :id",
        id=old_session_id,
    )[0]
    assert old_row["revoked_at"] is not None
    assert old_row["revoked_reason"] == "workspace_switched"

    new_row = workspace_env.rows(
        "SELECT tenant_id, revoked_at FROM auth_sessions WHERE id = :id",
        id=new_session_id,
    )[0]
    assert str(new_row["tenant_id"]) == str(tenant_b)
    assert new_row["revoked_at"] is None

    assert (
        workspace_env.client.get("/api/v1/auth/me", headers=_bearer(old_token)).status_code == 401
    )
    assert (
        workspace_env.client.get(
            "/api/v1/workspaces/current", headers=_bearer(old_token)
        ).status_code
        == 401
    )

    me = workspace_env.client.get("/api/v1/auth/me", headers=_bearer(new_token))
    assert me.status_code == 200
    assert me.json()["data"]["tenant_id"] == str(tenant_b)

    current = workspace_env.client.get("/api/v1/workspaces/current", headers=_bearer(new_token))
    assert current.status_code == 200
    current_data = current.json()["data"]
    assert current_data["id"] == str(tenant_b)
    assert [branch["code"] for branch in current_data["branches"]] == ["BET-01"]
    assert "ALP-01" not in str(current_data)
    assert "Toko Alpha" not in str(current_data)

    audits = workspace_env.rows(
        "SELECT tenant_id, action, metadata FROM audit_logs WHERE action = 'workspace.active.v1'"
    )
    assert len(audits) == 1
    assert str(audits[0]["tenant_id"]) == str(tenant_b)
    assert new_token not in str(audits[0]["metadata"] or {})

    stored = workspace_env.rows("SELECT response_payload FROM workspace_idempotency_records")
    assert len(stored) == 1
    assert new_token not in str(stored[0]["response_payload"])


def test_bdd_wsp_002_revoked_membership_blocks_selection_without_side_effects(
    workspace_env: WorkspaceEnv,
) -> None:
    slug_a = _slug("alpha")
    slug_b = _slug("revoked")
    tenant_a = _seed_workspace(workspace_env, name="Alpha", slug=slug_a)
    tenant_b = _seed_workspace(workspace_env, name="Revoked", slug=slug_b)
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(
        workspace_env, tenant_id=tenant_b, user_id=user_id, role="owner", status="revoked"
    )
    token, session_id = _login(workspace_env, email)

    response = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"
    assert workspace_env.scalar("SELECT count(*) FROM auth_sessions") == 1
    assert (
        workspace_env.scalar("SELECT revoked_at FROM auth_sessions WHERE id = :id", id=session_id)
        is None
    )
    assert (
        workspace_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'workspace.active.v1'")
        == 0
    )
    assert workspace_env.client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 200


def test_bdd_wsp_003_non_member_and_unknown_slug_return_identical_generic_error(
    workspace_env: WorkspaceEnv,
) -> None:
    slug_a = _slug("mine")
    slug_b = _slug("foreign")
    slug_r = _slug("revoked-msg")
    unknown_slug = _slug("missing")
    tenant_a = _seed_workspace(workspace_env, name="Mine", slug=slug_a)
    tenant_b = _seed_workspace(workspace_env, name="Secret Other Corp", slug=slug_b)
    tenant_r = _seed_workspace(workspace_env, name="Revoked Corp", slug=slug_r)
    _seed_user(workspace_env, tenant_id=tenant_b, role="owner")
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(
        workspace_env, tenant_id=tenant_r, user_id=user_id, role="member", status="revoked"
    )
    token, _ = _login(workspace_env, email)

    foreign_res = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    revoked_res = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_r},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    unknown_res = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": unknown_slug},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )

    assert foreign_res.status_code == 403
    assert revoked_res.status_code == 403
    assert unknown_res.status_code == 403
    assert foreign_res.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"
    assert revoked_res.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"
    assert unknown_res.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"
    assert foreign_res.json()["error"]["message"] == unknown_res.json()["error"]["message"]
    assert revoked_res.json()["error"]["message"] == unknown_res.json()["error"]["message"]
    assert slug_b not in foreign_res.json()["error"]["message"]
    assert "Secret Other Corp" not in foreign_res.json()["error"]["message"]
    assert str(tenant_b) not in foreign_res.json()["error"]["message"]
    assert workspace_env.scalar("SELECT count(*) FROM auth_sessions") == 1
    assert (
        workspace_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'workspace.active.v1'")
        == 0
    )


def test_bdd_wsp_004_select_idempotency_replay_and_conflict_without_storing_jwt(
    workspace_env: WorkspaceEnv,
) -> None:
    slug_a = _slug("orig")
    slug_b = _slug("target")
    slug_c = _slug("other")
    tenant_a = _seed_workspace(workspace_env, name="Orig", slug=slug_a)
    tenant_b = _seed_workspace(workspace_env, name="Target", slug=slug_b)
    tenant_c = _seed_workspace(workspace_env, name="Other", slug=slug_c)
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(workspace_env, tenant_id=tenant_b, user_id=user_id, role="owner")
    _seed_membership(workspace_env, tenant_id=tenant_c, user_id=user_id, role="owner")
    old_token, _ = _login(workspace_env, email)
    key = _key()

    first = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b},
        headers={**_bearer(old_token), "Idempotency-Key": key, "x-request-id": "req-first"},
    )
    assert first.status_code == 200, first.json()
    first_res = first.json()
    first_data = first_res["data"]
    rotated_token = first_data["token"]
    assert UUID(first_res["request_id"])

    stored_payloads = workspace_env.rows(
        "SELECT response_payload FROM workspace_idempotency_records"
    )
    assert len(stored_payloads) == 1
    serialized = str(stored_payloads[0]["response_payload"])
    assert rotated_token not in serialized
    assert old_token not in serialized

    audit_rows = workspace_env.rows(
        "SELECT metadata FROM audit_logs WHERE action = 'workspace.active.v1'"
    )
    assert len(audit_rows) == 1
    audit_serialized = str(audit_rows[0]["metadata"] or {})
    assert rotated_token not in audit_serialized
    assert old_token not in audit_serialized

    replay = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b},
        headers={**_bearer(rotated_token), "Idempotency-Key": key, "x-request-id": "req-replay"},
    )
    assert replay.status_code == 200, replay.json()
    replay_res = replay.json()
    assert UUID(replay_res["request_id"])
    assert first_res["request_id"] != replay_res["request_id"]
    assert replay_res["data"]["session_id"] == first_data["session_id"]
    assert workspace_env.scalar("SELECT count(*) FROM auth_sessions") == 2
    assert (
        workspace_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'workspace.active.v1'")
        == 1
    )

    conflict = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_c},
        headers={**_bearer(rotated_token), "Idempotency-Key": key},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_bdd_wsp_005_switch_active_workspace_rotates_session_and_isolates(
    workspace_env: WorkspaceEnv,
) -> None:
    slug_a = _slug("one")
    slug_b = _slug("two")
    tenant_a = _seed_workspace(
        workspace_env, name="Workspace One", slug=slug_a, branch=("One HQ", "ONE-01")
    )
    tenant_b = _seed_workspace(
        workspace_env, name="Workspace Two", slug=slug_b, branch=("Two HQ", "TWO-01")
    )
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(workspace_env, tenant_id=tenant_b, user_id=user_id, role="admin")
    old_token, old_session_id = _login(workspace_env, email)

    response = workspace_env.client.post(
        f"/api/v1/workspaces/{tenant_b}/switch",
        json={"slug": slug_b, "expected_version": 1},
        headers={**_bearer(old_token), "Idempotency-Key": _key()},
    )

    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    assert data["status"] == "active"
    assert data["event_type"] == "workspace.switched.v1"
    assert data["workspace"]["id"] == str(tenant_b)
    assert data["workspace"]["membership_role"] == "admin"
    new_token = data["token"]
    new_session_id = data["session_id"]
    assert new_session_id != old_session_id

    old_session = workspace_env.rows(
        "SELECT revoked_at, revoked_reason FROM auth_sessions WHERE id = :id",
        id=old_session_id,
    )[0]
    assert old_session["revoked_at"] is not None
    assert old_session["revoked_reason"] == "workspace_switched"

    assert (
        workspace_env.client.get("/api/v1/auth/me", headers=_bearer(old_token)).status_code == 401
    )
    assert (
        workspace_env.client.get(
            "/api/v1/workspaces/current", headers=_bearer(old_token)
        ).status_code
        == 401
    )

    me = workspace_env.client.get("/api/v1/auth/me", headers=_bearer(new_token))
    assert me.status_code == 200
    assert me.json()["data"]["tenant_id"] == str(tenant_b)
    assert me.json()["data"]["role"] == "admin"

    current = workspace_env.client.get("/api/v1/workspaces/current", headers=_bearer(new_token))
    assert current.status_code == 200
    assert current.json()["data"]["id"] == str(tenant_b)
    assert [branch["code"] for branch in current.json()["data"]["branches"]] == ["TWO-01"]
    assert "ONE-01" not in str(current.json()["data"])

    assert (
        workspace_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = 'workspace.switched.v1'"
        )
        == 1
    )
    stored = workspace_env.rows("SELECT response_payload FROM workspace_idempotency_records")
    assert len(stored) == 1
    assert new_token not in str(stored[0]["response_payload"])


def test_bdd_wsp_006_switch_invalid_target_leaves_previous_session_intact(
    workspace_env: WorkspaceEnv,
) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Active A", slug=_slug("active-a"))
    slug_b = _slug("active-b")
    tenant_b = _seed_workspace(workspace_env, name="Active B", slug=slug_b)
    tenant_c = _seed_workspace(workspace_env, name="Revoked C", slug=_slug("revoked-c"))
    slug_d = _slug("arch-d")
    tenant_d = _seed_workspace(workspace_env, name="Archived D", slug=slug_d, status="archived")
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_membership(workspace_env, tenant_id=tenant_b, user_id=user_id, role="owner")
    _seed_membership(
        workspace_env, tenant_id=tenant_c, user_id=user_id, role="owner", status="revoked"
    )
    _seed_membership(workspace_env, tenant_id=tenant_d, user_id=user_id, role="owner")
    token, session_id = _login(workspace_env, email)

    cases = [
        (uuid4(), {}),
        (tenant_b, {"slug": "wrong-slug"}),
        (tenant_c, {}),
        (tenant_d, {}),
    ]
    for target_id, body in cases:
        response = workspace_env.client.post(
            f"/api/v1/workspaces/{target_id}/switch",
            json=body,
            headers={**_bearer(token), "Idempotency-Key": _key()},
        )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"

    archived_select = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_d},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    assert archived_select.status_code == 403
    assert archived_select.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"

    assert workspace_env.scalar("SELECT count(*) FROM auth_sessions") == 1
    assert (
        workspace_env.scalar("SELECT revoked_at FROM auth_sessions WHERE id = :id", id=session_id)
        is None
    )
    assert (
        workspace_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = 'workspace.switched.v1'"
        )
        == 0
    )
    me = workspace_env.client.get("/api/v1/auth/me", headers=_bearer(token))
    assert me.status_code == 200
    assert me.json()["data"]["tenant_id"] == str(tenant_a)


def test_mid_session_membership_revocation_returns_401(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Alpha", slug=_slug("mid-a"))
    user_id, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    token, _ = _login(workspace_env, email)
    assert workspace_env.client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 200

    workspace_env.execute(
        "UPDATE workspace_memberships SET status = 'revoked' "
        "WHERE tenant_id = :tenant_id AND user_id = :user_id",
        tenant_id=tenant_a,
        user_id=user_id,
    )

    assert workspace_env.client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 401


def test_optimistic_concurrency_version_conflict(workspace_env: WorkspaceEnv) -> None:
    slug_a = _slug("ver-a")
    slug_b = _slug("ver-b")
    tenant_a = _seed_workspace(workspace_env, name="Ver A", slug=slug_a, version=2)
    tenant_b = _seed_workspace(workspace_env, name="Ver B", slug=slug_b, version=3)
    owner_id, owner_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    member_id, _ = _seed_user(workspace_env, tenant_id=tenant_a, role="member")
    _seed_membership(workspace_env, tenant_id=tenant_b, user_id=owner_id, role="owner")
    token, _ = _login(workspace_env, owner_email)

    select_res = workspace_env.client.post(
        "/api/v1/workspace/requests",
        json={"slug": slug_b, "expected_version": 1},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    switch_res = workspace_env.client.post(
        f"/api/v1/workspaces/{tenant_b}/switch",
        json={"expected_version": 1},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    update_res = workspace_env.client.patch(
        "/api/v1/workspaces/current",
        json={"expected_version": 1, "name": "Stale"},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    transfer_res = workspace_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        json={"new_owner_user_id": str(member_id), "expected_version": 1},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    archive_res = workspace_env.client.post(
        "/api/v1/workspaces/current/archive",
        json={"expected_version": 1},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )

    for response in (select_res, switch_res, update_res, transfer_res, archive_res):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "VERSION_CONFLICT"


def test_create_workspace_list_and_duplicate_slug_conflict(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Initial", slug=_slug("init"))
    _, email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    token, _ = _login(workspace_env, email)
    new_slug = _slug("kopi-nusantara")

    created = workspace_env.client.post(
        "/api/v1/workspaces",
        json={
            "name": "Kopi Nusantara",
            "slug": new_slug,
            "currency": "IDR",
            "timezone": "Asia/Jakarta",
            "business_hours": {"mon": {"open": "08:00", "close": "20:00"}},
        },
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    assert created.status_code == 201, created.json()
    data = created.json()["data"]
    assert set(data.keys()) >= WORKSPACE_DETAIL_KEYS
    assert data["slug"] == new_slug
    assert data["currency"] == "IDR"
    assert data["membership_role"] == "owner"

    duplicate = workspace_env.client.post(
        "/api/v1/workspaces",
        json={"name": "Duplicate", "slug": new_slug},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EXECUTION_CONFLICT"

    listing = workspace_env.client.get(
        "/api/v1/workspaces?limit=20&offset=0", headers=_bearer(token)
    )
    assert listing.status_code == 200
    body = listing.json()["data"]
    assert body["total"] == 2
    assert body["limit"] == 20
    assert body["offset"] == 0
    assert len(body["items"]) == 2
    for item in body["items"]:
        assert set(item.keys()) >= WORKSPACE_SUMMARY_KEYS


def test_update_workspace_identity_settings_rbac(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Old Name", slug=_slug("upd"))
    _, owner_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _, admin_email = _seed_user(workspace_env, tenant_id=tenant_a, role="admin")
    _, member_email = _seed_user(workspace_env, tenant_id=tenant_a, role="member")
    owner_token, _ = _login(workspace_env, owner_email)
    admin_token, _ = _login(workspace_env, admin_email)
    member_token, _ = _login(workspace_env, member_email)

    forbidden = workspace_env.client.patch(
        "/api/v1/workspaces/current",
        json={"expected_version": 1, "name": "Nope"},
        headers={**_bearer(member_token), "Idempotency-Key": _key()},
    )
    assert forbidden.status_code == 403

    owner_update = workspace_env.client.patch(
        "/api/v1/workspaces/current",
        json={
            "expected_version": 1,
            "name": "Toko Baru",
            "currency": "IDR",
            "timezone": "Asia/Makassar",
            "business_hours": {"mon": {"open": "09:00", "close": "18:00"}},
        },
        headers={**_bearer(owner_token), "Idempotency-Key": _key()},
    )
    assert owner_update.status_code == 200, owner_update.json()
    updated = owner_update.json()["data"]
    assert updated["name"] == "Toko Baru"
    assert updated["currency"] == "IDR"
    assert updated["timezone"] == "Asia/Makassar"
    assert updated["business_hours"] == {"mon": {"open": "09:00", "close": "18:00"}}
    assert updated["version"] == 2

    admin_update = workspace_env.client.patch(
        "/api/v1/workspaces/current",
        json={"expected_version": 2, "name": "Toko Admin"},
        headers={**_bearer(admin_token), "Idempotency-Key": _key()},
    )
    assert admin_update.status_code == 200, admin_update.json()
    assert admin_update.json()["data"]["name"] == "Toko Admin"
    assert admin_update.json()["data"]["version"] == 3


def test_branch_crud_and_tenant_isolation(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Tenant A", slug=_slug("br-a"))
    tenant_b = _seed_workspace(workspace_env, name="Tenant B", slug=_slug("br-b"))
    _, owner_a_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _, member_a_email = _seed_user(workspace_env, tenant_id=tenant_a, role="member")
    _, owner_b_email = _seed_user(workspace_env, tenant_id=tenant_b, role="owner")
    owner_a_token, _ = _login(workspace_env, owner_a_email)
    member_a_token, _ = _login(workspace_env, member_a_email)
    owner_b_token, _ = _login(workspace_env, owner_b_email)

    member_create = workspace_env.client.post(
        "/api/v1/workspaces/current/branches",
        json={"name": "Forbidden", "code": "NO-01"},
        headers={**_bearer(member_a_token), "Idempotency-Key": _key()},
    )
    assert member_create.status_code == 403

    created = workspace_env.client.post(
        "/api/v1/workspaces/current/branches",
        json={"name": "Cabang Pusat", "code": "HQ-01"},
        headers={**_bearer(owner_a_token), "Idempotency-Key": _key()},
    )
    assert created.status_code == 201, created.json()
    branch_id = created.json()["data"]["id"]

    updated = workspace_env.client.patch(
        f"/api/v1/workspaces/current/branches/{branch_id}",
        json={"name": "Cabang Utama", "code": "HQ-MAIN"},
        headers={**_bearer(owner_a_token), "Idempotency-Key": _key()},
    )
    assert updated.status_code == 200, updated.json()
    assert updated.json()["data"]["name"] == "Cabang Utama"
    assert updated.json()["data"]["code"] == "HQ-MAIN"

    other_current = workspace_env.client.get(
        "/api/v1/workspaces/current", headers=_bearer(owner_b_token)
    )
    assert other_current.status_code == 200
    assert other_current.json()["data"]["branches"] == []

    cross_patch = workspace_env.client.patch(
        f"/api/v1/workspaces/current/branches/{branch_id}",
        json={"name": "Hijack", "code": "HIJ"},
        headers={**_bearer(owner_b_token), "Idempotency-Key": _key()},
    )
    assert cross_patch.status_code == 404

    async def verify_scoped_branch() -> tuple[list[str], list[str]]:
        async with tenant_session_scope(workspace_env.session_factory, tenant_a) as session:
            rows_a = list(
                (
                    await session.execute(
                        sa.text("SELECT code FROM branches WHERE tenant_id = :t"),
                        {"t": tenant_a},
                    )
                ).scalars()
            )
        async with tenant_session_scope(workspace_env.session_factory, tenant_b) as session:
            rows_b = list(
                (
                    await session.execute(
                        sa.text("SELECT code FROM branches WHERE tenant_id = :t"),
                        {"t": tenant_b},
                    )
                ).scalars()
            )
        return rows_a, rows_b

    rows_a, rows_b = asyncio.run(verify_scoped_branch())
    assert rows_a == ["HQ-MAIN"]
    assert rows_b == []


def test_list_members_paginated(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Team A", slug=_slug("mem-a"))
    tenant_b = _seed_workspace(workspace_env, name="Team B", slug=_slug("mem-b"))
    _, owner_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _seed_user(workspace_env, tenant_id=tenant_a, role="admin")
    _seed_user(workspace_env, tenant_id=tenant_a, role="member")
    _seed_user(workspace_env, tenant_id=tenant_b, role="owner")
    token, _ = _login(workspace_env, owner_email)

    page = workspace_env.client.get(
        "/api/v1/workspaces/current/members?limit=2&offset=0",
        headers=_bearer(token),
    )
    assert page.status_code == 200, page.json()
    data = page.json()["data"]
    assert data["total"] == 3
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert len(data["items"]) == 2


def test_transfer_ownership_rbac(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(workspace_env, name="Own A", slug=_slug("own-a"))
    owner_id, owner_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _, admin_email = _seed_user(workspace_env, tenant_id=tenant_a, role="admin")
    member_id, _ = _seed_user(workspace_env, tenant_id=tenant_a, role="member")
    owner_token, _ = _login(workspace_env, owner_email)
    admin_token, _ = _login(workspace_env, admin_email)

    admin_attempt = workspace_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        json={"new_owner_user_id": str(member_id), "expected_version": 1},
        headers={**_bearer(admin_token), "Idempotency-Key": _key()},
    )
    assert admin_attempt.status_code == 403

    transfer = workspace_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        json={"new_owner_user_id": str(member_id), "expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key()},
    )
    assert transfer.status_code == 200, transfer.json()
    data = transfer.json()["data"]
    assert data["workspace_id"] == str(tenant_a)
    assert data["previous_owner_user_id"] == str(owner_id)
    assert data["new_owner_user_id"] == str(member_id)
    assert data["version"] == 2

    new_owner_role = workspace_env.scalar(
        "SELECT role FROM workspace_memberships WHERE tenant_id = :t AND user_id = :u",
        t=tenant_a,
        u=member_id,
    )
    assert new_owner_role == "owner"


def test_archive_workspace_revokes_all_sessions(workspace_env: WorkspaceEnv) -> None:
    slug_a = _slug("arch-target")
    tenant_a = _seed_workspace(workspace_env, name="Archive Me", slug=slug_a)
    _, owner_email = _seed_user(workspace_env, tenant_id=tenant_a, role="owner")
    _, admin_email = _seed_user(workspace_env, tenant_id=tenant_a, role="admin")
    owner_token, _ = _login(workspace_env, owner_email)
    admin_token, _ = _login(workspace_env, admin_email)

    admin_attempt = workspace_env.client.post(
        "/api/v1/workspaces/current/archive",
        json={"expected_version": 1},
        headers={**_bearer(admin_token), "Idempotency-Key": _key()},
    )
    assert admin_attempt.status_code == 403

    archived = workspace_env.client.post(
        "/api/v1/workspaces/current/archive",
        json={"expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key()},
    )
    assert archived.status_code == 200, archived.json()
    data = archived.json()["data"]
    assert data["workspace_id"] == str(tenant_a)
    assert data["status"] == "archived"
    assert data["revoked_sessions"] >= 2
    assert data["version"] == 2

    assert (
        workspace_env.scalar(
            "SELECT count(*) FROM auth_sessions WHERE tenant_id = :t AND revoked_at IS NULL",
            t=tenant_a,
        )
        == 0
    )
    assert (
        workspace_env.client.get("/api/v1/auth/me", headers=_bearer(owner_token)).status_code == 401
    )
    assert (
        workspace_env.client.get("/api/v1/auth/me", headers=_bearer(admin_token)).status_code == 401
    )


def test_tenant_session_scope_rls_proof(workspace_env: WorkspaceEnv) -> None:
    tenant_a = _seed_workspace(
        workspace_env, name="RLS Alpha", slug=_slug("rls-a"), branch=("Branch A", "BR-A")
    )
    tenant_b = _seed_workspace(
        workspace_env, name="RLS Beta", slug=_slug("rls-b"), branch=("Branch B", "BR-B")
    )
    role = f"rls_wsp_{uuid4().hex[:12]}"
    schema = workspace_env.schema
    workspace_env.execute(f'CREATE ROLE "{role}" NOLOGIN NOBYPASSRLS')
    workspace_env.execute(f'GRANT USAGE ON SCHEMA "{schema}" TO "{role}"')
    workspace_env.execute(
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "{schema}" TO "{role}"'
    )

    async def verify_rls() -> None:
        async with tenant_session_scope(workspace_env.session_factory, tenant_a) as session:
            await session.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
            branch_codes = list(
                (await session.execute(sa.text("SELECT code FROM branches"))).scalars()
            )
            profile_names = list(
                (await session.execute(sa.text("SELECT name FROM business_profiles"))).scalars()
            )
            assert branch_codes == ["BR-A"]
            assert profile_names == ["RLS Alpha"]

        async with tenant_session_scope(workspace_env.session_factory, tenant_b) as session:
            await session.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
            branch_codes = list(
                (await session.execute(sa.text("SELECT code FROM branches"))).scalars()
            )
            profile_names = list(
                (await session.execute(sa.text("SELECT name FROM business_profiles"))).scalars()
            )
            assert branch_codes == ["BR-B"]
            assert profile_names == ["RLS Beta"]

        async with workspace_env.session_factory() as session, session.begin():
            await session.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
            await session.execute(sa.text("SELECT set_config('app.tenant_id', '', true)"))
            empty_branches = (
                await session.execute(sa.text("SELECT count(*) FROM branches"))
            ).scalar()
            empty_profiles = (
                await session.execute(sa.text("SELECT count(*) FROM business_profiles"))
            ).scalar()
            assert empty_branches == 0
            assert empty_profiles == 0
            with pytest.raises(sa.exc.DBAPIError, match="row-level security"):
                await session.execute(
                    sa.text(
                        "INSERT INTO branches (id, tenant_id, name, code) "
                        "VALUES (:id, :tenant_id, 'Blocked', 'BLK')"
                    ),
                    {"id": str(uuid4()), "tenant_id": str(tenant_a)},
                )

    try:
        asyncio.run(verify_rls())
    finally:
        workspace_env.execute(
            f'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "{schema}" FROM "{role}"'
        )
        workspace_env.execute(f'REVOKE USAGE ON SCHEMA "{schema}" FROM "{role}"')
        workspace_env.execute(f'DROP ROLE "{role}"')


def test_transfer_ownership_idempotent_replay_and_archived_owner_deactivation(
    workspace_env: WorkspaceEnv,
) -> None:
    tenant_id = _seed_workspace(workspace_env, name="Transfer Co", slug=_slug("transfer-idem"))
    owner_id, owner_email = _seed_user(workspace_env, tenant_id=tenant_id, role="owner")
    member_id, _ = _seed_user(workspace_env, tenant_id=tenant_id, role="member")
    owner_token, _ = _login(workspace_env, owner_email)

    transfer_key = _key()
    payload = {"new_owner_user_id": str(member_id), "expected_version": 1}
    first = workspace_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        json=payload,
        headers={**_bearer(owner_token), "Idempotency-Key": transfer_key},
    )
    assert first.status_code == 200, first.json()
    replay = workspace_env.client.post(
        "/api/v1/workspaces/current/ownership/transfer",
        json=payload,
        headers={**_bearer(owner_token), "Idempotency-Key": transfer_key},
    )
    assert replay.status_code == 200, replay.json()
    assert replay.json()["data"] == first.json()["data"]
    assert (
        workspace_env.scalar(
            "SELECT count(*) FROM audit_logs "
            "WHERE tenant_id = :tenant_id AND action = 'workspace.ownership_transferred.v1'",
            tenant_id=tenant_id,
        )
        == 1
    )

    solo_tenant = _seed_workspace(workspace_env, name="Archive Solo", slug=_slug("archive-solo"))
    _, solo_email = _seed_user(workspace_env, tenant_id=solo_tenant, role="owner")
    solo_token, _ = _login(workspace_env, solo_email)
    archived = workspace_env.client.post(
        "/api/v1/workspaces/current/archive",
        json={"expected_version": 1},
        headers={**_bearer(solo_token), "Idempotency-Key": _key()},
    )
    assert archived.status_code == 200, archived.json()

    secondary_tenant = _seed_workspace(workspace_env, name="Secondary", slug=_slug("sec-active"))
    second_owner_id, second_email = _seed_user(
        workspace_env, tenant_id=secondary_tenant, role="owner"
    )
    _seed_membership(
        workspace_env, tenant_id=solo_tenant, user_id=second_owner_id, role="owner", status="active"
    )
    _seed_user(workspace_env, tenant_id=secondary_tenant, role="owner")
    second_token, _ = _login(workspace_env, second_email)
    deactivated = workspace_env.client.post(
        "/api/v1/auth/account/deactivate",
        headers={**_bearer(second_token), "Idempotency-Key": _key()},
    )
    assert deactivated.status_code == 200, deactivated.json()
    assert owner_id != member_id


def test_non_mutating_patch_skips_version_bump_and_audit(
    workspace_env: WorkspaceEnv,
) -> None:
    tenant_id = _seed_workspace(
        workspace_env, name="Stable Name", slug=_slug("stable-ws"), branch=("Main", "MN-01")
    )
    _, email = _seed_user(workspace_env, tenant_id=tenant_id, role="owner")
    token, _ = _login(workspace_env, email)

    patched = workspace_env.client.patch(
        "/api/v1/workspaces/current",
        json={"expected_version": 1, "name": "Stable Name"},
        headers={**_bearer(token), "Idempotency-Key": _key()},
    )
    assert patched.status_code == 200, patched.json()
    assert patched.json()["data"]["version"] == 1
    assert (
        workspace_env.scalar(
            "SELECT version FROM tenants WHERE id = :tenant_id", tenant_id=tenant_id
        )
        == 1
    )
    assert (
        workspace_env.scalar(
            "SELECT count(*) FROM audit_logs "
            "WHERE tenant_id = :tenant_id AND action = 'workspace.updated.v1'",
            tenant_id=tenant_id,
        )
        == 0
    )
