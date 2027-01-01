from __future__ import annotations

import asyncio
import json
import os
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.api.team_router import get_team_service
from oxii.core.config import AppEnv, get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.security import hash_password
from oxii.modules.team.idempotency import TeamIdempotencyGuard, request_fingerprint
from oxii.modules.team.rbac import BUILTIN_ROLE_PERMS, INVITABLE_ROLES
from oxii.modules.team.repository import ACTIVE_JOB_STATUSES
from oxii.modules.team.service import TeamService

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery staple"
SCHEMA_PREFIX = "test_team_"


@dataclass
class TeamEnv:
    app: FastAPI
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
def team_env() -> Iterator[TeamEnv]:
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
            yield TeamEnv(
                app=app,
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


def _key(prefix: str = "team-key") -> str:
    return f"{prefix}-{uuid4().hex}"


def _slug(prefix: str = "tm") -> str:
    return f"{prefix}-{uuid4().hex[:10]}"


def _email(prefix: str = "user") -> str:
    return f"{prefix}-{uuid4().hex[:10]}@example.test"


def _bearer(token: str, request_id: str | None = None) -> dict[str, str]:
    headers = {"authorization": f"Bearer {token}"}
    if request_id is not None:
        headers["x-request-id"] = request_id
    return headers


def _seed_workspace(env: TeamEnv, *, name: str = "Team Workspace", version: int = 1) -> UUID:
    tenant_id = uuid4()
    env.execute(
        "INSERT INTO tenants (id, name, slug, status, version) "
        "VALUES (:id, :name, :slug, 'active', :version)",
        id=tenant_id,
        name=name,
        slug=_slug(),
        version=version,
    )
    env.execute(
        "INSERT INTO business_profiles (id, tenant_id, name, currency) "
        "VALUES (:id, :tenant_id, :name, 'IDR')",
        id=uuid4(),
        tenant_id=tenant_id,
        name=name,
    )
    env.execute(
        "INSERT INTO workspace_settings (id, tenant_id, timezone, business_hours, version) "
        "VALUES (:id, :tenant_id, 'Asia/Jakarta', CAST(:hours AS jsonb), :version)",
        id=uuid4(),
        tenant_id=tenant_id,
        hours=json.dumps({}),
        version=version,
    )
    return tenant_id


def _seed_membership(
    env: TeamEnv,
    *,
    tenant_id: UUID,
    user_id: UUID,
    role: str = "staff",
    status: str = "active",
) -> UUID:
    member_id = uuid4()
    env.execute(
        "INSERT INTO workspace_memberships (id, tenant_id, user_id, role, status) "
        "VALUES (:id, :tenant_id, :user_id, :role, :status)",
        id=member_id,
        tenant_id=tenant_id,
        user_id=user_id,
        role=role,
        status=status,
    )
    return member_id


def _seed_user(
    env: TeamEnv,
    *,
    tenant_id: UUID,
    role: str = "owner",
    status: str = "active",
    membership_status: str = "active",
    email: str | None = None,
    verified: bool = True,
) -> tuple[UUID, UUID, str]:
    user_id = uuid4()
    user_email = (email or _email(role)).strip().lower()
    verified_at = datetime.now(UTC) if verified else None
    env.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role, status, email_verified_at) "
        "VALUES (:id, :tenant_id, :email, :password_hash, :role, :status, :verified_at)",
        id=user_id,
        tenant_id=tenant_id,
        email=user_email,
        password_hash=hash_password(PASSWORD),
        role=role,
        status=status,
        verified_at=verified_at,
    )
    member_id = _seed_membership(
        env,
        tenant_id=tenant_id,
        user_id=user_id,
        role=role,
        status=membership_status,
    )
    return user_id, member_id, user_email


def _seed_job(
    env: TeamEnv,
    *,
    tenant_id: UUID,
    user_id: UUID,
    status: str,
    task: str = "Execute operational workflow",
) -> UUID:
    job_id = uuid4()
    env.execute(
        "INSERT INTO jobs (id, tenant_id, user_id, task, job_type, status, "
        "attempt_count, max_attempts) "
        "VALUES (:id, :tenant_id, :user_id, :task, 'agent_run', :status, 0, 3)",
        id=job_id,
        tenant_id=tenant_id,
        user_id=user_id,
        task=task,
        status=status,
    )
    return job_id


def _login(env: TeamEnv, email: str) -> tuple[str, str]:
    response = env.client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    return data["token"], data["session_id"]


def _invite(
    env: TeamEnv,
    token: str,
    *,
    email: str,
    role: str = "staff",
    expires_in_hours: int = 72,
    reason: str | None = None,
    idempotency_key: str | None = None,
    request_id: str | None = None,
) -> Any:
    payload: dict[str, Any] = {
        "email": email,
        "role": role,
        "expires_in_hours": expires_in_hours,
    }
    if reason is not None:
        payload["reason"] = reason
    return env.client.post(
        "/api/v1/team/requests",
        json=payload,
        headers={
            **_bearer(token, request_id),
            "Idempotency-Key": idempotency_key or _key("inv"),
        },
    )


@pytest.mark.parametrize("role", INVITABLE_ROLES)
def test_bdd_tem_001_invite_each_limited_role_stores_only_hash_and_audits(
    team_env: TeamEnv, role: str
) -> None:
    tenant_id = _seed_workspace(team_env)
    owner_id, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    invitee_email = _email(f"invite-{role}")
    key = _key("inv-role")

    response = _invite(
        team_env,
        owner_token,
        email=f"  {invitee_email.upper()}  ",
        role=role,
        expires_in_hours=24,
        reason="Quarterly onboarding",
        idempotency_key=key,
    )

    assert response.status_code == 201, response.json()
    data = response.json()["data"]
    assert data["status"] == "invited"
    assert data["event_type"] == "team.invited.v1"
    raw_token = data["invite_token"]
    assert isinstance(raw_token, str) and len(raw_token) >= 40
    invitation = data["invitation"]
    assert invitation["tenant_id"] == str(tenant_id)
    assert invitation["email"] == invitee_email
    assert invitation["role"] == role
    assert invitation["permissions"] == sorted(BUILTIN_ROLE_PERMS[role])
    assert invitation["status"] == "pending"
    assert invitation["version"] == 1
    assert invitation["invited_by_user_id"] == str(owner_id)

    expires_at = datetime.fromisoformat(invitation["expires_at"])
    remaining = expires_at - datetime.now(UTC)
    assert timedelta(hours=23) <= remaining <= timedelta(hours=25)

    inv_row = team_env.rows(
        "SELECT token_hash, status, email, role FROM team_invitations WHERE id = :id",
        id=invitation["id"],
    )[0]
    assert inv_row["status"] == "pending"
    assert inv_row["token_hash"] != raw_token
    assert len(inv_row["token_hash"]) == 64
    assert raw_token not in str(inv_row)

    audits = team_env.rows(
        "SELECT action, resource_id, metadata FROM audit_logs "
        "WHERE tenant_id = :t AND action = 'team.invited.v1'",
        t=tenant_id,
    )
    assert len(audits) == 1
    assert audits[0]["resource_id"] == invitation["id"]
    assert raw_token not in str(audits[0]["metadata"])

    idem_rows = team_env.rows(
        "SELECT response_payload FROM team_idempotency_records "
        "WHERE actor_user_id = :u AND idempotency_key = :k",
        u=owner_id,
        k=key,
    )
    assert len(idem_rows) == 1
    assert raw_token not in str(idem_rows[0]["response_payload"])

    replay = _invite(
        team_env,
        owner_token,
        email=invitee_email,
        role=role,
        expires_in_hours=24,
        reason="Quarterly onboarding",
        idempotency_key=key,
        request_id="req-replay-token-redacted",
    )
    assert replay.status_code == 201, replay.json()
    assert replay.json()["data"]["invite_token"] is None
    assert replay.json()["data"]["invitation"]["id"] == invitation["id"]


@pytest.mark.parametrize("env_mode", [AppEnv.PREVIEW, AppEnv.PRODUCTION])
def test_invite_token_suppressed_in_preview_and_production(
    team_env: TeamEnv, env_mode: AppEnv
) -> None:
    tenant_id = _seed_workspace(team_env)
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)

    override_settings = get_settings().model_copy(update={"app_env": env_mode})
    team_env.app.dependency_overrides[get_team_service] = lambda: TeamService(
        settings=override_settings, session_factory=team_env.session_factory
    )
    try:
        response = _invite(
            team_env,
            owner_token,
            email=_email("prod-invite"),
            role="staff",
        )
    finally:
        team_env.app.dependency_overrides.pop(get_team_service, None)

    assert response.status_code == 201, response.json()
    assert response.json()["data"]["status"] == "invited"
    assert response.json()["data"]["invite_token"] is None


def test_bdd_tem_002_invite_existing_active_member_rejected_without_side_effects(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env)
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, _, member_email = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    owner_token, _ = _login(team_env, owner_email)

    response = _invite(
        team_env,
        owner_token,
        email=f"  {member_email.upper()}  ",
        role="manager",
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MEMBER_ALREADY_EXISTS"
    assert team_env.scalar("SELECT count(*) FROM team_invitations") == 0
    assert team_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'team.invited.v1'") == 0


def test_duplicate_pending_invite_sequential_and_reinvite_after_terminal_states(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Alpha")
    tenant_b = _seed_workspace(team_env, name="Beta")
    _, _, owner_a_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    _, _, invitee_email = _seed_user(team_env, tenant_id=tenant_b, role="staff")
    owner_token, _ = _login(team_env, owner_a_email)
    invitee_token, _ = _login(team_env, invitee_email)

    first = _invite(team_env, owner_token, email=invitee_email, role="staff")
    assert first.status_code == 201
    first_id = first.json()["data"]["invitation"]["id"]

    duplicate = _invite(team_env, owner_token, email=invitee_email, role="manager")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "INVITATION_CONFLICT"
    assert (
        team_env.scalar(
            "SELECT count(*) FROM team_invitations WHERE tenant_id = :t AND email = :e",
            t=tenant_a,
            e=invitee_email,
        )
        == 1
    )

    revoked = team_env.client.post(
        f"/api/v1/team/invitations/{first_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("rev")},
    )
    assert revoked.status_code == 200

    second = _invite(team_env, owner_token, email=invitee_email, role="manager")
    assert second.status_code == 201
    second_token = second.json()["data"]["invite_token"]

    rejected = team_env.client.post(
        "/api/v1/team/invitations/reject",
        json={"token": second_token},
        headers={**_bearer(invitee_token), "Idempotency-Key": _key("rej")},
    )
    assert rejected.status_code == 200
    assert rejected.json()["data"]["status"] == "rejected"

    third = _invite(team_env, owner_token, email=invitee_email, role="approver")
    assert third.status_code == 201
    third_id = third.json()["data"]["invitation"]["id"]
    third_token = third.json()["data"]["invite_token"]
    team_env.execute(
        "UPDATE team_invitations SET expires_at = now() - interval '2 hours' WHERE id = :id",
        id=third_id,
    )
    expired_attempt = team_env.client.post(
        "/api/v1/team/invitations/accept",
        json={"token": third_token},
        headers={**_bearer(invitee_token), "Idempotency-Key": _key("exp")},
    )
    assert expired_attempt.status_code == 404
    assert (
        team_env.scalar("SELECT status FROM team_invitations WHERE id = :id", id=third_id)
        == "expired"
    )

    fourth = _invite(team_env, owner_token, email=invitee_email, role="viewer")
    assert fourth.status_code == 201
    assert fourth.json()["data"]["invitation"]["status"] == "pending"


def test_concurrent_duplicate_pending_invite_race_lets_exactly_one_win(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env)
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    target_email = _email("race-dup")
    worker_count = 10
    barrier = threading.Barrier(worker_count)

    def worker(idx: int) -> tuple[int, str | None]:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            response = client.post(
                "/api/v1/team/requests",
                json={"email": target_email, "role": "staff"},
                headers={
                    **_bearer(owner_token),
                    "Idempotency-Key": f"race-dup-{idx}-{uuid4().hex}",
                },
            )
            code = None if response.status_code < 400 else response.json()["error"]["code"]
            return response.status_code, code

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        results = list(pool.map(worker, range(worker_count)))

    winners = [item for item in results if item[0] == 201]
    conflicts = [item for item in results if item == (409, "INVITATION_CONFLICT")]
    assert len(winners) == 1
    assert len(conflicts) == worker_count - 1
    assert (
        team_env.scalar(
            "SELECT count(*) FROM team_invitations "
            "WHERE tenant_id = :t AND email = :e AND status = 'pending'",
            t=tenant_id,
            e=target_email,
        )
        == 1
    )
    assert (
        team_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE tenant_id = :t AND action = 'team.invited.v1'",
            t=tenant_id,
        )
        == 1
    )


def test_bdd_tem_003_unauthorized_roles_and_cross_tenant_actors_rejected(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Tenant A")
    tenant_b = _seed_workspace(team_env, name="Tenant B")
    _, _, owner_a_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    _, manager_member_id, manager_email = _seed_user(team_env, tenant_id=tenant_a, role="manager")
    _, staff_member_id, staff_email = _seed_user(team_env, tenant_id=tenant_a, role="staff")
    _, _, viewer_email = _seed_user(team_env, tenant_id=tenant_a, role="viewer")
    _, _, owner_b_email = _seed_user(team_env, tenant_id=tenant_b, role="owner")

    owner_a_token, _ = _login(team_env, owner_a_email)
    manager_token, _ = _login(team_env, manager_email)
    staff_token, _ = _login(team_env, staff_email)
    viewer_token, _ = _login(team_env, viewer_email)
    owner_b_token, _ = _login(team_env, owner_b_email)

    invite_res = _invite(team_env, owner_a_token, email=_email("target-a"), role="staff")
    assert invite_res.status_code == 201
    invite_a_id = invite_res.json()["data"]["invitation"]["id"]

    for forbidden_token in (manager_token, staff_token, viewer_token):
        assert (
            _invite(team_env, forbidden_token, email=_email("nope"), role="staff").status_code
            == 403
        )
        assert (
            team_env.client.get(
                "/api/v1/team/invitations", headers=_bearer(forbidden_token)
            ).status_code
            == 403
        )
        assert (
            team_env.client.post(
                f"/api/v1/team/invitations/{invite_a_id}/revoke",
                json={"expected_version": 1},
                headers={**_bearer(forbidden_token), "Idempotency-Key": _key("forb-rev")},
            ).status_code
            == 403
        )
        assert (
            team_env.client.patch(
                f"/api/v1/team/members/{staff_member_id}/role",
                json={"role": "viewer", "expected_version": 1},
                headers={**_bearer(forbidden_token), "Idempotency-Key": _key("forb-role")},
            ).status_code
            == 403
        )
        assert (
            team_env.client.post(
                f"/api/v1/team/members/{staff_member_id}/remove",
                json={"expected_version": 1},
                headers={**_bearer(forbidden_token), "Idempotency-Key": _key("forb-rem")},
            ).status_code
            == 403
        )
        assert (
            team_env.client.patch(
                "/api/v1/team/permissions",
                json={"role": "staff", "permission": "team:invite", "granted": True},
                headers={**_bearer(forbidden_token), "Idempotency-Key": _key("forb-perm")},
            ).status_code
            == 403
        )

    for no_view_token in (staff_token, viewer_token):
        assert (
            team_env.client.get("/api/v1/team/members", headers=_bearer(no_view_token)).status_code
            == 403
        )
        assert (
            team_env.client.get("/api/v1/team/activity", headers=_bearer(no_view_token)).status_code
            == 403
        )

    cross_revoke = team_env.client.post(
        f"/api/v1/team/invitations/{invite_a_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(owner_b_token), "Idempotency-Key": _key("cross-rev")},
    )
    cross_role = team_env.client.patch(
        f"/api/v1/team/members/{manager_member_id}/role",
        json={"role": "viewer", "expected_version": 1},
        headers={**_bearer(owner_b_token), "Idempotency-Key": _key("cross-role")},
    )
    cross_remove = team_env.client.post(
        f"/api/v1/team/members/{manager_member_id}/remove",
        json={"expected_version": 1},
        headers={**_bearer(owner_b_token), "Idempotency-Key": _key("cross-rem")},
    )
    assert cross_revoke.status_code == 404
    assert cross_role.status_code == 404
    assert cross_remove.status_code == 404
    assert (
        team_env.scalar("SELECT status FROM team_invitations WHERE id = :id", id=invite_a_id)
        == "pending"
    )
    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE id = :id", id=manager_member_id
        )
        == "active"
    )


def test_bdd_tem_004_idempotency_replay_and_conflict_across_all_mutations(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Idem A")
    tenant_b = _seed_workspace(team_env, name="Idem B")
    owner_id, _, owner_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    _, target_member_id, _ = _seed_user(team_env, tenant_id=tenant_a, role="staff")
    _, _, invitee_email = _seed_user(team_env, tenant_id=tenant_b, role="staff")
    _, _, rejectee_email = _seed_user(team_env, tenant_id=tenant_b, role="viewer")
    owner_token, _ = _login(team_env, owner_email)
    invitee_token, _ = _login(team_env, invitee_email)
    rejectee_token, _ = _login(team_env, rejectee_email)

    inv_key = _key("idem-inv")
    inv_email = _email("idem-rev")
    inv_1 = _invite(
        team_env,
        owner_token,
        email=inv_email,
        role="staff",
        idempotency_key=inv_key,
        request_id="req-inv-1",
    )
    inv_2 = _invite(
        team_env,
        owner_token,
        email=inv_email,
        role="staff",
        idempotency_key=inv_key,
        request_id="req-inv-2",
    )
    assert inv_1.status_code == 201 and inv_2.status_code == 201
    assert inv_1.json()["data"]["invitation"]["id"] == inv_2.json()["data"]["invitation"]["id"]
    assert inv_2.json()["data"]["invite_token"] is None
    inv_conflict = _invite(
        team_env,
        owner_token,
        email=inv_email,
        role="manager",
        idempotency_key=inv_key,
    )
    assert inv_conflict.status_code == 409
    assert inv_conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    inv_id = inv_1.json()["data"]["invitation"]["id"]
    rev_key = _key("idem-rev")
    rev_1 = team_env.client.post(
        f"/api/v1/team/invitations/{inv_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(owner_token, "req-rev-1"), "Idempotency-Key": rev_key},
    )
    rev_2 = team_env.client.post(
        f"/api/v1/team/invitations/{inv_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(owner_token, "req-rev-2"), "Idempotency-Key": rev_key},
    )
    assert rev_1.status_code == 200 and rev_2.status_code == 200
    assert rev_1.json()["data"] == rev_2.json()["data"]
    assert (
        team_env.client.post(
            f"/api/v1/team/invitations/{inv_id}/revoke",
            json={"expected_version": 2},
            headers={**_bearer(owner_token), "Idempotency-Key": rev_key},
        ).status_code
        == 409
    )

    acc_inv = _invite(team_env, owner_token, email=invitee_email, role="staff")
    acc_token = acc_inv.json()["data"]["invite_token"]
    acc_key = _key("idem-acc")
    acc_1 = team_env.client.post(
        "/api/v1/team/invitations/accept",
        json={"token": acc_token},
        headers={**_bearer(invitee_token, "req-acc-1"), "Idempotency-Key": acc_key},
    )
    acc_2 = team_env.client.post(
        "/api/v1/team/invitations/accept",
        json={"token": acc_token},
        headers={**_bearer(invitee_token, "req-acc-2"), "Idempotency-Key": acc_key},
    )
    assert acc_1.status_code == 200 and acc_2.status_code == 200
    assert acc_1.json()["data"] == acc_2.json()["data"]

    rej_inv = _invite(team_env, owner_token, email=rejectee_email, role="viewer")
    rej_token = rej_inv.json()["data"]["invite_token"]
    rej_key = _key("idem-rej")
    rej_1 = team_env.client.post(
        "/api/v1/team/invitations/reject",
        json={"token": rej_token},
        headers={**_bearer(rejectee_token, "req-rej-1"), "Idempotency-Key": rej_key},
    )
    rej_2 = team_env.client.post(
        "/api/v1/team/invitations/reject",
        json={"token": rej_token},
        headers={**_bearer(rejectee_token, "req-rej-2"), "Idempotency-Key": rej_key},
    )
    assert rej_1.status_code == 200 and rej_2.status_code == 200
    assert rej_1.json()["data"] == rej_2.json()["data"]

    role_key = _key("idem-role")
    role_1 = team_env.client.patch(
        f"/api/v1/team/members/{target_member_id}/role",
        json={"role": "manager", "expected_version": 1},
        headers={**_bearer(owner_token, "req-role-1"), "Idempotency-Key": role_key},
    )
    role_2 = team_env.client.patch(
        f"/api/v1/team/members/{target_member_id}/role",
        json={"role": "manager", "expected_version": 1},
        headers={**_bearer(owner_token, "req-role-2"), "Idempotency-Key": role_key},
    )
    assert role_1.status_code == 200 and role_2.status_code == 200
    assert role_1.json()["data"] == role_2.json()["data"]
    assert role_1.json()["data"]["version"] == 2

    perm_key = _key("idem-perm")
    perm_1 = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "staff", "permission": "audit:read", "granted": True},
        headers={**_bearer(owner_token, "req-perm-1"), "Idempotency-Key": perm_key},
    )
    perm_2 = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "staff", "permission": "audit:read", "granted": True},
        headers={**_bearer(owner_token, "req-perm-2"), "Idempotency-Key": perm_key},
    )
    assert perm_1.status_code == 200 and perm_2.status_code == 200
    assert perm_1.json()["data"] == perm_2.json()["data"]
    assert (
        team_env.scalar(
            "SELECT count(*) FROM audit_logs "
            "WHERE tenant_id = :t AND action = 'team.permission_updated.v1'",
            t=tenant_a,
        )
        == 1
    )

    rem_key = _key("idem-rem")
    rem_1 = team_env.client.post(
        f"/api/v1/team/members/{target_member_id}/remove",
        json={"expected_version": 2},
        headers={**_bearer(owner_token, "req-rem-1"), "Idempotency-Key": rem_key},
    )
    rem_2 = team_env.client.post(
        f"/api/v1/team/members/{target_member_id}/remove",
        json={"expected_version": 2},
        headers={**_bearer(owner_token, "req-rem-2"), "Idempotency-Key": rem_key},
    )
    assert rem_1.status_code == 200 and rem_2.status_code == 200
    assert rem_1.json()["data"] == rem_2.json()["data"]
    assert (
        team_env.scalar(
            "SELECT count(*) FROM audit_logs "
            "WHERE tenant_id = :t AND action = 'team.member_removed.v1'",
            t=tenant_a,
        )
        == 1
    )

    cross_op = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "staff", "permission": "audit:read", "granted": False},
        headers={**_bearer(owner_token), "Idempotency-Key": inv_key},
    )
    assert cross_op.status_code == 409
    assert cross_op.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    expired_key = _key("expired-record")
    expired_hash = request_fingerprint("team_invite", "expired")
    team_env.execute(
        "INSERT INTO team_idempotency_records "
        "(id, actor_user_id, idempotency_key, operation, request_hash, "
        "response_status, response_payload, expires_at) "
        "VALUES (:id, :u, :k, 'team_invite', :h, 201, CAST(:p AS jsonb), "
        "now() - interval '1 hour')",
        id=uuid4(),
        u=owner_id,
        k=expired_key,
        h=expired_hash,
        p=json.dumps({"status": "invited"}),
    )

    async def check_expired() -> Any:
        guard = TeamIdempotencyGuard(session_factory=team_env.session_factory, ttl_seconds=3600)
        return await guard.replay(
            actor_user_id=owner_id,
            key=expired_key,
            operation="team_invite",
            request_hash=expired_hash,
        )

    assert asyncio.run(check_expired()) is None


def test_concurrent_same_idempotency_key_resolves_to_single_effect(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env)
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    target_email = _email("race-idem")
    shared_key = _key("race-idem")
    worker_count = 6
    barrier = threading.Barrier(worker_count)

    def worker(_: int) -> tuple[int, str | None]:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            response = client.post(
                "/api/v1/team/requests",
                json={"email": target_email, "role": "staff"},
                headers={**_bearer(owner_token), "Idempotency-Key": shared_key},
            )
            inv_id = (
                response.json()["data"]["invitation"]["id"] if response.status_code == 201 else None
            )
            return response.status_code, inv_id

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        results = list(pool.map(worker, range(worker_count)))

    assert all(status == 201 for status, _ in results)
    assert len({inv_id for _, inv_id in results}) == 1
    assert (
        team_env.scalar(
            "SELECT count(*) FROM team_invitations WHERE tenant_id = :t AND email = :e",
            t=tenant_id,
            e=target_email,
        )
        == 1
    )
    assert (
        team_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE tenant_id = :t AND action = 'team.invited.v1'",
            t=tenant_id,
        )
        == 1
    )


def test_invitation_accept_reject_revoke_lifecycle_and_negative_paths(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Lifecycle A")
    tenant_b = _seed_workspace(team_env, name="Lifecycle B")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    invitee_id, _, invitee_email = _seed_user(
        team_env, tenant_id=tenant_b, role="staff", verified=True
    )
    unverified_id, _, unverified_email = _seed_user(
        team_env, tenant_id=tenant_b, role="staff", verified=False
    )
    _, _, wrong_email = _seed_user(team_env, tenant_id=tenant_b, role="staff", verified=True)
    owner_token, _ = _login(team_env, owner_email)
    invitee_token, _ = _login(team_env, invitee_email)
    unverified_token, _ = _login(team_env, unverified_email)
    wrong_token, _ = _login(team_env, wrong_email)

    revoked_membership_id = _seed_membership(
        team_env,
        tenant_id=tenant_a,
        user_id=invitee_id,
        role="viewer",
        status="revoked",
    )

    inv_res = _invite(team_env, owner_token, email=invitee_email, role="manager")
    inv_id = inv_res.json()["data"]["invitation"]["id"]
    raw_token = inv_res.json()["data"]["invite_token"]

    assert (
        team_env.client.post(
            "/api/v1/team/invitations/accept",
            json={"token": raw_token},
            headers={**_bearer(wrong_token), "Idempotency-Key": _key("wrong-acc")},
        ).status_code
        == 404
    )
    assert (
        team_env.client.post(
            "/api/v1/team/invitations/reject",
            json={"token": raw_token},
            headers={**_bearer(wrong_token), "Idempotency-Key": _key("wrong-rej")},
        ).status_code
        == 404
    )
    assert (
        team_env.client.post(
            f"/api/v1/team/invitations/{inv_id}/revoke",
            json={"expected_version": 99},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("stale-rev")},
        ).status_code
        == 409
    )

    accepted = team_env.client.post(
        "/api/v1/team/invitations/accept",
        json={"token": raw_token},
        headers={**_bearer(invitee_token), "Idempotency-Key": _key("ok-acc")},
    )
    assert accepted.status_code == 200, accepted.json()
    acc_data = accepted.json()["data"]
    assert acc_data["status"] == "accepted"
    assert acc_data["membership_id"] == str(revoked_membership_id)
    assert acc_data["event_type"] == "team.invitation_accepted.v1"

    m_row = team_env.rows(
        "SELECT role, status FROM workspace_memberships WHERE id = :id",
        id=revoked_membership_id,
    )[0]
    assert m_row == {"role": "manager", "status": "active"}

    assert (
        team_env.client.post(
            "/api/v1/team/invitations/accept",
            json={"token": raw_token},
            headers={**_bearer(invitee_token), "Idempotency-Key": _key("replay-acc")},
        ).status_code
        == 404
    )
    assert (
        team_env.client.post(
            f"/api/v1/team/invitations/{inv_id}/revoke",
            json={"expected_version": 2},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("rev-after-acc")},
        ).status_code
        == 404
    )

    unv_res = _invite(team_env, owner_token, email=unverified_email, role="staff")
    unv_token = unv_res.json()["data"]["invite_token"]
    assert (
        team_env.client.post(
            "/api/v1/team/invitations/accept",
            json={"token": unv_token},
            headers={**_bearer(unverified_token), "Idempotency-Key": _key("unv-acc")},
        ).status_code
        == 404
    )
    unv_rej = team_env.client.post(
        "/api/v1/team/invitations/reject",
        json={"token": unv_token},
        headers={**_bearer(unverified_token), "Idempotency-Key": _key("unv-rej")},
    )
    assert unv_rej.status_code == 200
    assert unv_rej.json()["data"]["status"] == "rejected"
    assert unverified_id != invitee_id

    rev_inv = _invite(team_env, owner_token, email=_email("revoked-only"), role="viewer")
    rev_inv_id = rev_inv.json()["data"]["invitation"]["id"]
    rev_token = rev_inv.json()["data"]["invite_token"]
    assert (
        team_env.client.post(
            f"/api/v1/team/invitations/{rev_inv_id}/revoke",
            json={"expected_version": 1},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("rev-only")},
        ).status_code
        == 200
    )
    assert (
        team_env.client.post(
            "/api/v1/team/invitations/accept",
            json={"token": rev_token},
            headers={**_bearer(wrong_token), "Idempotency-Key": _key("acc-rev")},
        ).status_code
        == 404
    )

    listing = team_env.client.get(
        "/api/v1/team/invitations?status=rejected&limit=10&offset=0",
        headers=_bearer(owner_token),
    )
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] == 1
    assert listing.json()["data"]["items"][0]["status"] == "rejected"


def test_concurrent_accept_vs_revoke_race_lets_exactly_one_win(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Race Accept A")
    tenant_b = _seed_workspace(team_env, name="Race Accept B")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    invitee_id, _, invitee_email = _seed_user(
        team_env, tenant_id=tenant_b, role="staff", verified=True
    )
    owner_token, _ = _login(team_env, owner_email)
    invitee_token, _ = _login(team_env, invitee_email)

    inv_res = _invite(team_env, owner_token, email=invitee_email, role="staff")
    inv_id = inv_res.json()["data"]["invitation"]["id"]
    raw_token = inv_res.json()["data"]["invite_token"]
    barrier = threading.Barrier(2)

    def do_accept() -> tuple[str, int]:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            response = client.post(
                "/api/v1/team/invitations/accept",
                json={"token": raw_token},
                headers={**_bearer(invitee_token), "Idempotency-Key": _key("race-acc")},
            )
            return "accept", response.status_code

    def do_revoke() -> tuple[str, int]:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            response = client.post(
                f"/api/v1/team/invitations/{inv_id}/revoke",
                json={"expected_version": 1},
                headers={**_bearer(owner_token), "Idempotency-Key": _key("race-rev")},
            )
            return "revoke", response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(do_accept), pool.submit(do_revoke)]
        outcomes = dict(future.result() for future in futures)

    assert sorted(outcomes.values()) == [200, 404]
    final_status = team_env.scalar("SELECT status FROM team_invitations WHERE id = :id", id=inv_id)
    membership_count = team_env.scalar(
        "SELECT count(*) FROM workspace_memberships "
        "WHERE tenant_id = :t AND user_id = :u AND status = 'active'",
        t=tenant_a,
        u=invitee_id,
    )
    if outcomes["accept"] == 200:
        assert final_status == "accepted"
        assert membership_count == 1
    else:
        assert final_status == "revoked"
        assert membership_count == 0


def test_members_roles_permissions_and_activity_governance(team_env: TeamEnv) -> None:
    tenant_a = _seed_workspace(team_env, name="Gov A")
    tenant_b = _seed_workspace(team_env, name="Gov B")
    owner_id, owner_member_id, owner_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    _, admin_member_id, admin_email = _seed_user(team_env, tenant_id=tenant_a, role="admin")
    staff_id, staff_member_id, staff_email = _seed_user(team_env, tenant_id=tenant_a, role="staff")
    _, revoked_member_id, _ = _seed_user(
        team_env, tenant_id=tenant_a, role="viewer", membership_status="revoked"
    )
    _, _, owner_b_email = _seed_user(team_env, tenant_id=tenant_b, role="owner")

    _seed_job(team_env, tenant_id=tenant_a, user_id=staff_id, status="queued")
    _seed_job(team_env, tenant_id=tenant_a, user_id=staff_id, status="running")
    _seed_job(team_env, tenant_id=tenant_a, user_id=staff_id, status="completed")
    _seed_job(team_env, tenant_id=tenant_a, user_id=staff_id, status="failed")

    owner_token, _ = _login(team_env, owner_email)
    admin_token, _ = _login(team_env, admin_email)
    staff_token, _ = _login(team_env, staff_email)
    owner_b_token, _ = _login(team_env, owner_b_email)

    members_res = team_env.client.get(
        "/api/v1/team/members?limit=2&offset=0", headers=_bearer(owner_token)
    )
    assert members_res.status_code == 200
    assert members_res.json()["data"]["total"] == 4
    assert len(members_res.json()["data"]["items"]) == 2

    all_members = team_env.client.get(
        "/api/v1/team/members?limit=20&offset=0", headers=_bearer(owner_token)
    ).json()["data"]["items"]
    staff_entry = next(item for item in all_members if item["user_id"] == str(staff_id))
    assert staff_entry["active_jobs_count"] == 2

    assert (
        team_env.client.patch(
            f"/api/v1/team/members/{owner_member_id}/role",
            json={"role": "admin", "expected_version": 1},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("sole-demote")},
        ).status_code
        == 409
    )
    assert (
        team_env.client.patch(
            f"/api/v1/team/members/{owner_member_id}/role",
            json={"role": "admin", "expected_version": 1},
            headers={**_bearer(admin_token), "Idempotency-Key": _key("adm-own")},
        ).status_code
        == 403
    )
    assert (
        team_env.client.patch(
            f"/api/v1/team/members/{admin_member_id}/role",
            json={"role": "staff", "expected_version": 1},
            headers={**_bearer(admin_token), "Idempotency-Key": _key("adm-adm")},
        ).status_code
        == 403
    )
    assert (
        team_env.client.patch(
            f"/api/v1/team/members/{revoked_member_id}/role",
            json={"role": "staff", "expected_version": 1},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("rev-role")},
        ).status_code
        == 404
    )

    same_role = team_env.client.patch(
        f"/api/v1/team/members/{staff_member_id}/role",
        json={"role": "staff", "expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("same-role")},
    )
    assert same_role.status_code == 200
    assert same_role.json()["data"]["version"] == 1
    assert (
        team_env.scalar(
            "SELECT count(*) FROM audit_logs "
            "WHERE tenant_id = :t AND action = 'team.role_updated.v1'",
            t=tenant_a,
        )
        == 0
    )

    promoted = team_env.client.patch(
        f"/api/v1/team/members/{staff_member_id}/role",
        json={"role": "approver", "expected_version": 1, "reason": "Promoted"},
        headers={**_bearer(admin_token), "Idempotency-Key": _key("adm-staff")},
    )
    assert promoted.status_code == 200
    assert promoted.json()["data"]["role"] == "approver"
    assert promoted.json()["data"]["version"] == 2

    assert (
        team_env.client.patch(
            f"/api/v1/team/members/{staff_member_id}/role",
            json={"role": "staff", "expected_version": 1},
            headers={**_bearer(owner_token), "Idempotency-Key": _key("stale-role")},
        ).status_code
        == 409
    )

    assert (
        team_env.client.get("/api/v1/team/permissions", headers=_bearer(staff_token)).status_code
        == 200
    )
    assert (
        team_env.client.patch(
            "/api/v1/team/permissions",
            json={"role": "approver", "permission": "team:invite", "granted": True},
            headers={**_bearer(admin_token), "Idempotency-Key": _key("adm-perm")},
        ).status_code
        == 403
    )

    grant = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "approver", "permission": "team:invite", "granted": True},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("grant-perm")},
    )
    assert grant.status_code == 200
    assert "team:invite" in grant.json()["data"]["effective"]["approver"]

    assert (
        _invite(team_env, staff_token, email=_email("via-override"), role="viewer").status_code
        == 201
    )

    tenant_b_perms = team_env.client.get(
        "/api/v1/team/permissions", headers=_bearer(owner_b_token)
    ).json()["data"]
    assert tenant_b_perms["overrides"] == []
    assert "team:invite" not in tenant_b_perms["effective"]["approver"]

    revoke_perm = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "approver", "permission": "team:invite", "granted": False},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("revoke-perm")},
    )
    assert revoke_perm.status_code == 200
    assert revoke_perm.json()["data"]["overrides"][0]["version"] == 2
    assert (
        _invite(team_env, staff_token, email=_email("blocked-again"), role="viewer").status_code
        == 403
    )

    team_env.execute(
        "INSERT INTO audit_logs (id, tenant_id, user_id, action, resource_type, metadata) "
        "VALUES (:id, :t, :u, 'workspace.updated.v1', 'workspace', CAST('{}' AS jsonb))",
        id=uuid4(),
        t=tenant_a,
        u=owner_id,
    )
    activity_a = team_env.client.get(
        "/api/v1/team/activity?limit=50&offset=0", headers=_bearer(owner_token)
    )
    assert activity_a.status_code == 200
    actions = [item["action"] for item in activity_a.json()["data"]["items"]]
    assert actions
    assert all(action.startswith("team.") for action in actions)
    assert "workspace.updated.v1" not in actions

    activity_b = team_env.client.get(
        "/api/v1/team/activity?limit=50&offset=0", headers=_bearer(owner_b_token)
    )
    assert activity_b.status_code == 200
    assert activity_b.json()["data"]["total"] == 0


def test_bdd_tem_005_remove_member_reassigns_all_active_jobs_and_revokes_sessions(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Remove Co")
    owner_id, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    target_id, target_member_id, target_email = _seed_user(
        team_env, tenant_id=tenant_id, role="staff"
    )
    assignee_id, _, _ = _seed_user(team_env, tenant_id=tenant_id, role="manager")
    owner_token, _ = _login(team_env, owner_email)
    target_token_1, _ = _login(team_env, target_email)
    target_token_2, _ = _login(team_env, target_email)

    active_ids = [
        _seed_job(team_env, tenant_id=tenant_id, user_id=target_id, status=status)
        for status in ACTIVE_JOB_STATUSES
    ]
    terminal_ids = [
        _seed_job(team_env, tenant_id=tenant_id, user_id=target_id, status=status)
        for status in ("completed", "failed", "cancelled", "dispatch_failed")
    ]

    response = team_env.client.post(
        f"/api/v1/team/members/{target_member_id}/remove",
        json={
            "expected_version": 1,
            "reassign_to_user_id": str(assignee_id),
            "reason": "Offboarding",
        },
        headers={**_bearer(owner_token), "Idempotency-Key": _key("rem-ok")},
    )

    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    assert data["member_id"] == str(target_member_id)
    assert data["user_id"] == str(target_id)
    assert data["status"] == "revoked"
    assert data["reassigned_jobs_count"] == len(ACTIVE_JOB_STATUSES)
    assert data["revoked_sessions_count"] == 2
    assert data["version"] == 2
    assert data["event_type"] == "team.member_removed.v1"

    for job_id in active_ids:
        assert str(team_env.scalar("SELECT user_id FROM jobs WHERE id = :id", id=job_id)) == str(
            assignee_id
        )
        events = team_env.rows(
            "SELECT event_type, payload FROM job_events "
            "WHERE job_id = :id AND event_type = 'job.reassigned'",
            id=job_id,
        )
        assert len(events) == 1
        assert events[0]["payload"]["from_user_id"] == str(target_id)
        assert events[0]["payload"]["to_user_id"] == str(assignee_id)

    for job_id in terminal_ids:
        assert str(team_env.scalar("SELECT user_id FROM jobs WHERE id = :id", id=job_id)) == str(
            target_id
        )

    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE id = :id", id=target_member_id
        )
        == "revoked"
    )
    sessions = team_env.rows(
        "SELECT revoked_at, revoked_reason FROM auth_sessions "
        "WHERE tenant_id = :t AND user_id = :u",
        t=tenant_id,
        u=target_id,
    )
    assert len(sessions) == 2
    assert all(row["revoked_at"] is not None for row in sessions)
    assert all(row["revoked_reason"] == "member_removed" for row in sessions)

    for old_jwt in (target_token_1, target_token_2):
        assert team_env.client.get("/api/v1/auth/me", headers=_bearer(old_jwt)).status_code == 401
        assert (
            team_env.client.get("/api/v1/workspaces/current", headers=_bearer(old_jwt)).status_code
            == 401
        )

    assert team_env.scalar("SELECT version FROM tenants WHERE id = :t", t=tenant_id) == 2
    audits = team_env.rows(
        "SELECT user_id, resource_id, metadata FROM audit_logs "
        "WHERE tenant_id = :t AND action = 'team.member_removed.v1'",
        t=tenant_id,
    )
    assert len(audits) == 1
    assert str(audits[0]["user_id"]) == str(owner_id)
    assert audits[0]["resource_id"] == str(target_member_id)
    assert audits[0]["metadata"]["reassigned_jobs_count"] == len(ACTIVE_JOB_STATUSES)
    assert audits[0]["metadata"]["revoked_sessions_count"] == 2


def test_remove_member_without_active_jobs_needs_no_reassignment(team_env: TeamEnv) -> None:
    tenant_id = _seed_workspace(team_env)
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, target_member_id, target_email = _seed_user(team_env, tenant_id=tenant_id, role="viewer")
    owner_token, _ = _login(team_env, owner_email)
    target_token, _ = _login(team_env, target_email)

    response = team_env.client.post(
        f"/api/v1/team/members/{target_member_id}/remove",
        json={"expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("rem-no-jobs")},
    )
    assert response.status_code == 200
    assert response.json()["data"]["reassigned_jobs_count"] == 0
    assert team_env.client.get("/api/v1/auth/me", headers=_bearer(target_token)).status_code == 401


def test_bdd_tem_006_remove_member_rejects_invalid_preconditions_without_partial_state(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="Guard A")
    tenant_b = _seed_workspace(team_env, name="Guard B")
    _, owner_member_id, owner_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    _, admin_member_id, admin_email = _seed_user(team_env, tenant_id=tenant_a, role="admin")
    target_id, target_member_id, target_email = _seed_user(
        team_env, tenant_id=tenant_a, role="staff"
    )
    revoked_user_id, _, _ = _seed_user(
        team_env, tenant_id=tenant_a, role="staff", membership_status="revoked"
    )
    inactive_user_id, _, _ = _seed_user(
        team_env, tenant_id=tenant_a, role="staff", status="deactivated"
    )
    foreign_user_id, foreign_member_id, _ = _seed_user(team_env, tenant_id=tenant_b, role="owner")
    active_job_id = _seed_job(
        team_env, tenant_id=tenant_a, user_id=target_id, status="awaiting_approval"
    )

    owner_token, _ = _login(team_env, owner_email)
    admin_token, _ = _login(team_env, admin_email)
    target_token, _ = _login(team_env, target_email)

    cases: list[tuple[str, UUID, dict[str, Any], int, str]] = [
        (owner_token, owner_member_id, {"expected_version": 1}, 409, "ACCOUNT_OWNERSHIP_CONFLICT"),
        (owner_token, target_member_id, {"expected_version": 1}, 409, "ACTIVE_WORK_UNASSIGNED"),
        (
            owner_token,
            target_member_id,
            {"expected_version": 1, "reassign_to_user_id": str(target_id)},
            409,
            "ACTIVE_WORK_UNASSIGNED",
        ),
        (
            owner_token,
            target_member_id,
            {"expected_version": 1, "reassign_to_user_id": str(revoked_user_id)},
            409,
            "ACTIVE_WORK_UNASSIGNED",
        ),
        (
            owner_token,
            target_member_id,
            {"expected_version": 1, "reassign_to_user_id": str(foreign_user_id)},
            409,
            "ACTIVE_WORK_UNASSIGNED",
        ),
        (
            owner_token,
            target_member_id,
            {"expected_version": 1, "reassign_to_user_id": str(inactive_user_id)},
            409,
            "ACTIVE_WORK_UNASSIGNED",
        ),
        (owner_token, target_member_id, {"expected_version": 99}, 409, "VERSION_CONFLICT"),
        (admin_token, owner_member_id, {"expected_version": 1}, 403, "FORBIDDEN"),
        (admin_token, admin_member_id, {"expected_version": 1}, 403, "FORBIDDEN"),
        (owner_token, foreign_member_id, {"expected_version": 1}, 404, "NOT_FOUND"),
    ]

    for caller_token, member_id, body, expected_status, expected_code in cases:
        response = team_env.client.post(
            f"/api/v1/team/members/{member_id}/remove",
            json=body,
            headers={**_bearer(caller_token), "Idempotency-Key": _key("neg-rem")},
        )
        assert response.status_code == expected_status, (body, response.json())
        assert response.json()["error"]["code"] == expected_code

    revoked_member_id = team_env.scalar(
        "SELECT id FROM workspace_memberships WHERE user_id = :u", u=revoked_user_id
    )
    already_revoked = team_env.client.post(
        f"/api/v1/team/members/{revoked_member_id}/remove",
        json={"expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("already-rem")},
    )
    assert already_revoked.status_code == 409
    assert already_revoked.json()["error"]["code"] == "EXECUTION_CONFLICT"

    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE id = :id", id=target_member_id
        )
        == "active"
    )
    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE id = :id", id=owner_member_id
        )
        == "active"
    )
    assert str(team_env.scalar("SELECT user_id FROM jobs WHERE id = :id", id=active_job_id)) == str(
        target_id
    )
    assert team_env.scalar("SELECT count(*) FROM job_events") == 0
    assert team_env.scalar("SELECT version FROM tenants WHERE id = :t", t=tenant_a) == 1
    assert (
        team_env.scalar("SELECT count(*) FROM audit_logs WHERE action = 'team.member_removed.v1'")
        == 0
    )
    assert team_env.client.get("/api/v1/auth/me", headers=_bearer(target_token)).status_code == 200


def test_concurrent_mutual_co_owner_removal_never_leaves_zero_owners(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Co-Owners")
    _, owner_1_member_id, owner_1_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, owner_2_member_id, owner_2_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    token_1, _ = _login(team_env, owner_1_email)
    token_2, _ = _login(team_env, owner_2_email)
    barrier = threading.Barrier(2)

    def remove_other(caller_token: str, target_member_id: UUID) -> int:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            response = client.post(
                f"/api/v1/team/members/{target_member_id}/remove",
                json={"expected_version": 1},
                headers={**_bearer(caller_token), "Idempotency-Key": _key("co-own")},
            )
            return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(remove_other, token_1, owner_2_member_id)
        f2 = pool.submit(remove_other, token_2, owner_1_member_id)
        statuses = sorted([f1.result(), f2.result()])

    assert statuses[0] == 200
    assert statuses[1] in {403, 409}
    active_owners = team_env.scalar(
        "SELECT count(*) FROM workspace_memberships "
        "WHERE tenant_id = :t AND role = 'owner' AND status = 'active'",
        t=tenant_id,
    )
    assert active_owners == 1


def test_switch_retired_while_removal_still_scopes_to_that_workspace(
    team_env: TeamEnv,
) -> None:
    tenant_a = _seed_workspace(team_env, name="WS A")
    tenant_b = _seed_workspace(team_env, name="WS B")
    _, _, owner_a_email = _seed_user(team_env, tenant_id=tenant_a, role="owner")
    member_user_id, member_a_id, member_email = _seed_user(
        team_env, tenant_id=tenant_a, role="staff"
    )
    _seed_membership(
        team_env, tenant_id=tenant_b, user_id=member_user_id, role="manager", status="active"
    )

    owner_a_token, _ = _login(team_env, owner_a_email)
    member_token, _ = _login(team_env, member_email)

    switch_res = team_env.client.post(
        f"/api/v1/workspaces/{tenant_b}/switch",
        json={"expected_version": 1},
        headers={**_bearer(member_token), "Idempotency-Key": _key("sw-b")},
    )
    assert switch_res.status_code == 410
    assert switch_res.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"
    assert team_env.scalar("SELECT count(*) FROM auth_sessions") == 2
    assert team_env.client.get("/api/v1/auth/me", headers=_bearer(member_token)).status_code == 200

    removed = team_env.client.post(
        f"/api/v1/team/members/{member_a_id}/remove",
        json={"expected_version": 1},
        headers={**_bearer(owner_a_token), "Idempotency-Key": _key("rem-multi")},
    )
    assert removed.status_code == 200, removed.json()
    assert removed.json()["data"]["status"] == "revoked"
    assert team_env.client.get("/api/v1/auth/me", headers=_bearer(member_token)).status_code == 401
    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE tenant_id = :t AND user_id = :u",
            t=tenant_b,
            u=member_user_id,
        )
        == "active"
    )


def test_admin_cannot_invite_or_promote_to_admin(team_env: TeamEnv) -> None:
    tenant_id = _seed_workspace(team_env, name="Escalation Guard")
    _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, _, admin_email = _seed_user(team_env, tenant_id=tenant_id, role="admin")
    _, staff_member_id, _ = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    admin_token, _ = _login(team_env, admin_email)

    invite_admin = _invite(
        team_env,
        admin_token,
        email=_email("new-admin"),
        role="admin",
    )
    assert invite_admin.status_code == 403
    assert invite_admin.json()["error"]["code"] == "FORBIDDEN"

    promote_admin = team_env.client.patch(
        f"/api/v1/team/members/{staff_member_id}/role",
        json={"role": "admin", "expected_version": 1},
        headers={**_bearer(admin_token), "Idempotency-Key": _key("prom-adm")},
    )
    assert promote_admin.status_code == 403
    assert promote_admin.json()["error"]["code"] == "FORBIDDEN"


def test_list_invitations_rejects_invalid_status_filter(team_env: TeamEnv) -> None:
    tenant_id = _seed_workspace(team_env, name="Status Filter")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)

    bad = team_env.client.get(
        "/api/v1/team/invitations?status=invalid",
        headers=_bearer(owner_token),
    )
    assert bad.status_code == 422

    ok = team_env.client.get(
        "/api/v1/team/invitations?status=pending",
        headers=_bearer(owner_token),
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["total"] == 0


def test_expired_idempotency_key_allows_fresh_http_invite(team_env: TeamEnv) -> None:
    tenant_id = _seed_workspace(team_env, name="Expired Key HTTP")
    owner_id, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    reused_key = _key("expired-http")
    old_hash = request_fingerprint("team_invite", "old-body")
    team_env.execute(
        "INSERT INTO team_idempotency_records "
        "(id, actor_user_id, idempotency_key, operation, request_hash, "
        "response_status, response_payload, expires_at) "
        "VALUES (:id, :u, :k, 'team_invite', :h, 201, CAST(:p AS jsonb), "
        "now() - interval '2 hours')",
        id=uuid4(),
        u=owner_id,
        k=reused_key,
        h=old_hash,
        p=json.dumps({"status": "invited"}),
    )

    fresh_email = _email("fresh-after-expiry")
    response = _invite(
        team_env,
        owner_token,
        email=fresh_email,
        role="staff",
        idempotency_key=reused_key,
    )
    assert response.status_code == 201
    assert response.json()["data"]["invitation"]["email"] == fresh_email
    assert response.json()["data"]["invite_token"] is not None


def test_admin_cannot_revoke_owner_admin_invitation(team_env: TeamEnv) -> None:
    tenant_id = _seed_workspace(team_env, name="Revoke Admin Guard")
    _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, _, admin_email = _seed_user(team_env, tenant_id=tenant_id, role="admin")
    owner_token, _ = _login(team_env, owner_email)
    admin_token, _ = _login(team_env, admin_email)

    created = _invite(team_env, owner_token, email=_email("target-adm"), role="admin")
    assert created.status_code == 201
    invitation_id = created.json()["data"]["invitation"]["id"]

    denied = team_env.client.post(
        f"/api/v1/team/invitations/{invitation_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(admin_token), "Idempotency-Key": _key("adm-rev")},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "FORBIDDEN"
    assert (
        team_env.scalar("SELECT status FROM team_invitations WHERE id = :id", id=invitation_id)
        == "pending"
    )


def test_overdue_pending_invitation_auto_expires_on_list_reinvite_and_revoke(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Auto Expire")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    target_email = _email("overdue")

    first = _invite(team_env, owner_token, email=target_email, role="staff")
    assert first.status_code == 201
    first_id = first.json()["data"]["invitation"]["id"]
    team_env.execute(
        "UPDATE team_invitations SET expires_at = now() - interval '1 hour' WHERE id = :id",
        id=first_id,
    )

    listed = team_env.client.get("/api/v1/team/invitations", headers=_bearer(owner_token))
    assert listed.status_code == 200
    assert listed.json()["data"]["items"][0]["status"] == "expired"
    pending = team_env.client.get(
        "/api/v1/team/invitations?status=pending", headers=_bearer(owner_token)
    )
    assert pending.status_code == 200
    assert pending.json()["data"]["total"] == 0

    second = _invite(team_env, owner_token, email=target_email, role="manager")
    assert second.status_code == 201
    second_id = second.json()["data"]["invitation"]["id"]
    assert second_id != first_id

    team_env.execute(
        "UPDATE team_invitations SET expires_at = now() - interval '30 minutes' WHERE id = :id",
        id=second_id,
    )
    revoke_overdue = team_env.client.post(
        f"/api/v1/team/invitations/{second_id}/revoke",
        json={"expected_version": 1},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("rev-exp")},
    )
    assert revoke_overdue.status_code == 404
    assert revoke_overdue.json()["error"]["code"] == "INVITATION_UNAVAILABLE"
    assert (
        team_env.scalar("SELECT status FROM team_invitations WHERE id = :id", id=second_id)
        == "expired"
    )


def test_concurrent_permission_first_write_with_distinct_keys_has_no_500(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Perm Race")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    owner_token, _ = _login(team_env, owner_email)
    workers = 4
    barrier = threading.Barrier(workers)

    def send_override(idx: int) -> int:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            res = client.patch(
                "/api/v1/team/permissions",
                json={"role": "staff", "permission": "audit:read", "granted": idx % 2 == 0},
                headers={**_bearer(owner_token), "Idempotency-Key": _key(f"perm-race-{idx}")},
            )
            return res.status_code

    with ThreadPoolExecutor(max_workers=workers) as pool:
        statuses = list(pool.map(send_override, range(workers)))

    assert all(code == 200 for code in statuses), statuses
    row = team_env.rows(
        "SELECT version FROM team_role_permissions "
        "WHERE tenant_id = :t AND role = 'staff' AND permission = 'audit:read'",
        t=tenant_id,
    )
    assert len(row) == 1
    assert row[0]["version"] == workers


def test_concurrent_accept_invitation_and_remove_member_no_deadlock(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Lock Order A")
    tenant_b = _seed_workspace(team_env, name="Lock Order B")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    revoked_user_id, _, revoked_email = _seed_user(team_env, tenant_id=tenant_b, role="staff")
    _seed_membership(
        team_env, tenant_id=tenant_id, user_id=revoked_user_id, role="staff", status="revoked"
    )
    _, active_member_id, _ = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    _, _, reassign_email = _seed_user(team_env, tenant_id=tenant_id, role="manager")
    reassign_user_id = team_env.scalar("SELECT id FROM users WHERE email = :e", e=reassign_email)
    owner_token, _ = _login(team_env, owner_email)
    revoked_token, _ = _login(team_env, revoked_email)

    created = _invite(team_env, owner_token, email=revoked_email, role="staff")
    assert created.status_code == 201
    raw_token = created.json()["data"]["invite_token"]
    barrier = threading.Barrier(2)

    def do_accept() -> int:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            return client.post(
                "/api/v1/team/invitations/accept",
                json={"token": raw_token},
                headers={**_bearer(revoked_token), "Idempotency-Key": _key("acc-dl")},
            ).status_code

    def do_remove() -> int:
        with TestClient(team_env.app, raise_server_exceptions=False) as client:
            barrier.wait()
            return client.post(
                f"/api/v1/team/members/{active_member_id}/remove",
                json={"expected_version": 1, "reassign_to_user_id": str(reassign_user_id)},
                headers={**_bearer(owner_token), "Idempotency-Key": _key("rem-dl")},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        acc_fut = pool.submit(do_accept)
        rem_fut = pool.submit(do_remove)
        acc_code, rem_code = acc_fut.result(), rem_fut.result()

    assert acc_code == 200
    assert rem_code == 200
    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE tenant_id = :t AND user_id = :u",
            t=tenant_id,
            u=revoked_user_id,
        )
        == "active"
    )
    assert (
        team_env.scalar(
            "SELECT status FROM workspace_memberships WHERE id = :id", id=active_member_id
        )
        == "revoked"
    )


def test_unauthorized_caller_gets_403_not_404_for_unknown_member_id(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Oracle Guard")
    _, _, staff_email = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    staff_token, _ = _login(team_env, staff_email)
    random_member_id = uuid4()

    role_res = team_env.client.patch(
        f"/api/v1/team/members/{random_member_id}/role",
        json={"role": "manager", "expected_version": 1},
        headers={**_bearer(staff_token), "Idempotency-Key": _key("orc-role")},
    )
    assert role_res.status_code == 403
    assert role_res.json()["error"]["code"] == "FORBIDDEN"

    remove_res = team_env.client.post(
        f"/api/v1/team/members/{random_member_id}/remove",
        json={"expected_version": 1},
        headers={**_bearer(staff_token), "Idempotency-Key": _key("orc-rem")},
    )
    assert remove_res.status_code == 403
    assert remove_res.json()["error"]["code"] == "FORBIDDEN"


def test_list_members_allows_manage_members_without_view_activity(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Custom Members Role")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    _, _, staff_email = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    owner_token, _ = _login(team_env, owner_email)
    staff_token, _ = _login(team_env, staff_email)

    grant_res = team_env.client.patch(
        "/api/v1/team/permissions",
        json={"role": "staff", "permission": "team:manage_members", "granted": True},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("grant-mm")},
    )
    assert grant_res.status_code == 200

    list_res = team_env.client.get("/api/v1/team/members", headers=_bearer(staff_token))
    assert list_res.status_code == 200
    assert list_res.json()["data"]["total"] == 2


def test_remove_member_rejects_reassignment_to_role_without_jobs_write(
    team_env: TeamEnv,
) -> None:
    tenant_id = _seed_workspace(team_env, name="Jobs Write Guard")
    _, _, owner_email = _seed_user(team_env, tenant_id=tenant_id, role="owner")
    staff_user_id, staff_member_id, _ = _seed_user(team_env, tenant_id=tenant_id, role="staff")
    viewer_user_id, _, _ = _seed_user(team_env, tenant_id=tenant_id, role="viewer")
    _seed_job(team_env, tenant_id=tenant_id, user_id=staff_user_id, status="running")
    owner_token, _ = _login(team_env, owner_email)

    bad_res = team_env.client.post(
        f"/api/v1/team/members/{staff_member_id}/remove",
        json={"expected_version": 1, "reassign_to_user_id": str(viewer_user_id)},
        headers={**_bearer(owner_token), "Idempotency-Key": _key("bad-viewer-job")},
    )
    assert bad_res.status_code == 409
    assert bad_res.json()["error"]["code"] == "ACTIVE_WORK_UNASSIGNED"
    assert "jobs:write" in bad_res.json()["error"]["message"]
