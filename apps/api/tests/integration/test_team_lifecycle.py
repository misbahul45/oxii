from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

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
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.models import AuditLog
from oxii.modules.auth.models import AuthSession
from oxii.modules.team.service import TeamService
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import BusinessOwnership, WorkspaceMembership

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_team_retire_"


@dataclass
class TeamEnv:
    app: Any
    client: TestClient
    session_factory: async_sessionmaker[AsyncSession]
    schema: str


@pytest.fixture
def team_env() -> Iterator[TeamEnv]:
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert direct.host in {"postgres", "localhost", "127.0.0.1"}
    assert direct.database == "oxii"
    schema = f"{SCHEMA_PREFIX}{uuid.uuid4().hex}"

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
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory

    with TestClient(app) as client:
        yield TeamEnv(app=app, client=client, session_factory=session_factory, schema=schema)

    app.dependency_overrides.clear()
    app_engine.sync_engine.dispose()
    with admin.begin() as connection:
        connection.execute(sa.schema.DropSchema(schema, cascade=True, if_exists=True))
    admin.dispose()


async def _seed_actor(
    env: TeamEnv,
    *,
    role: str,
    membership_role: str | None = None,
    membership_status: str = "active",
    with_membership: bool = True,
    with_ownership: bool = False,
    tenant_status: str = "active",
    tenant_id: uuid.UUID | None = None,
    token_tenant_id: uuid.UUID | None = None,
) -> tuple[uuid.UUID, uuid.UUID, str]:
    now = datetime.now(UTC)
    email = f"{uuid.uuid4().hex}@example.test"
    async with env.session_factory() as session, session.begin():
        if tenant_id is None:
            tenant = Tenant(
                name="Biz",
                slug=f"biz-{uuid.uuid4().hex[:10]}",
                status=tenant_status,
            )
            session.add(tenant)
            await session.flush()
            resolved_tenant_id = tenant.id
        else:
            resolved_tenant_id = tenant_id
        user = User(
            tenant_id=resolved_tenant_id,
            email=email,
            role=role,
            status="active",
            password_hash="unused",
            email_verified_at=now,
        )
        session.add(user)
        await session.flush()
        if with_membership:
            session.add(
                WorkspaceMembership(
                    tenant_id=resolved_tenant_id,
                    user_id=user.id,
                    role=membership_role or role,
                    status=membership_status,
                )
            )
        if with_ownership:
            session.add(
                BusinessOwnership(
                    tenant_id=resolved_tenant_id,
                    owner_user_id=user.id,
                    ownership_status="verified",
                    onboarding_status="CONFIRMED",
                    business_category="retail",
                    version=1,
                    verified_at=now,
                )
            )
        effective_token_tenant = token_tenant_id or resolved_tenant_id
        auth_session = AuthSession(
            user_id=user.id,
            tenant_id=effective_token_tenant,
            expires_at=now + timedelta(hours=2),
        )
        session.add(auth_session)
        await session.flush()
        token = create_session_token(
            user_id=user.id,
            tenant_id=effective_token_tenant,
            email=email,
            role=membership_role or role,
            session_id=auth_session.id,
            secret=get_settings().session_secret_value,
            ttl_seconds=3600,
        )
        return resolved_tenant_id, user.id, token


async def _seed_audit(
    env: TeamEnv,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    action: str,
    resource_type: str = "team_invitation",
    details: Any = None,
) -> uuid.UUID:
    async with env.session_factory() as session, session.begin():
        entry = AuditLog(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(uuid.uuid4()),
            details={"note": "legacy"} if details is None else details,
        )
        session.add(entry)
        await session.flush()
        return entry.id


@pytest.mark.asyncio
async def test_retired_team_endpoints_return_410_no_store_and_zero_side_effects(
    team_env: TeamEnv,
) -> None:
    tenant_a, user_a, token_a = await _seed_actor(team_env, role="owner", membership_role="owner")
    tenant_b, user_b, token_b = await _seed_actor(
        team_env, role="USER", membership_role="USER", with_ownership=True
    )
    _, _, ws_admin_token = await _seed_actor(team_env, role="admin", membership_role="admin")
    _, _, admin_token = await _seed_actor(team_env, role="ADMIN", membership_role="ADMIN")
    _, _, staff_token = await _seed_actor(team_env, role="staff", membership_role="staff")
    _, _, revoked_token = await _seed_actor(
        team_env,
        role="owner",
        membership_role="owner",
        membership_status="revoked",
        with_ownership=True,
    )
    _, _, inactive_tenant_token = await _seed_actor(
        team_env,
        role="owner",
        membership_role="owner",
        with_ownership=True,
        tenant_status="archived",
    )
    _, _, mismatched_tenant_token = await _seed_actor(
        team_env,
        role="owner",
        membership_role="owner",
        with_ownership=True,
        token_tenant_id=tenant_a,
    )

    multi_tenant_1, multi_user, multi_token = await _seed_actor(
        team_env, role="owner", membership_role="owner"
    )
    async with team_env.session_factory() as session, session.begin():
        extra_tenant = Tenant(name="Extra", slug=f"biz-{uuid.uuid4().hex[:10]}", status="active")
        session.add(extra_tenant)
        await session.flush()
        session.add(
            WorkspaceMembership(
                tenant_id=extra_tenant.id,
                user_id=multi_user,
                role="owner",
                status="active",
            )
        )

    audit_a1 = await _seed_audit(
        team_env,
        tenant_id=tenant_a,
        user_id=user_a,
        action="team.invited.v1",
        details={"email": "legacy@toko.id", "role": "staff"},
    )
    audit_a2 = await _seed_audit(
        team_env,
        tenant_id=tenant_a,
        user_id=user_a,
        action="team.role_updated.v1",
        resource_type="workspace_membership",
        details={"previous_role": "staff", "role": "manager"},
    )
    await _seed_audit(team_env, tenant_id=tenant_a, user_id=user_a, action="workspace.updated.v1")
    audit_b = await _seed_audit(
        team_env,
        tenant_id=tenant_b,
        user_id=user_b,
        action="team.member_removed.v1",
        details=["legacy-list-payload"],
    )
    await _seed_audit(
        team_env, tenant_id=multi_tenant_1, user_id=multi_user, action="team.invited.v1"
    )

    async with team_env.session_factory() as session:
        audit_count_before = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM audit_logs"))).scalar() or 0
        )
        inv_count_before = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM team_invitations"))).scalar() or 0
        )
        mem_count_before = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM workspace_memberships"))).scalar()
            or 0
        )

    headers_a = {"Authorization": f"Bearer {token_a}"}
    key_headers = {**headers_a, "Idempotency-Key": str(uuid.uuid4())}
    fake_id = uuid.uuid4()

    retired_calls = [
        team_env.client.post(
            "/api/v1/team/requests",
            headers=key_headers,
            json={"email": "x@example.test", "role": "staff", "expires_in_hours": 72},
        ),
        team_env.client.get("/api/v1/team/invitations", headers=headers_a),
        team_env.client.post(
            f"/api/v1/team/invitations/{fake_id}/revoke",
            headers=key_headers,
            json={"expected_version": 1},
        ),
        team_env.client.post(
            "/api/v1/team/invitations/accept",
            headers=key_headers,
            json={"token": "a" * 32},
        ),
        team_env.client.post(
            "/api/v1/team/invitations/reject",
            headers=key_headers,
            json={"token": "a" * 32},
        ),
        team_env.client.get("/api/v1/team/members", headers=headers_a),
        team_env.client.patch(
            f"/api/v1/team/members/{fake_id}/role",
            headers=key_headers,
            json={"role": "staff", "expected_version": 1},
        ),
        team_env.client.post(
            f"/api/v1/team/members/{fake_id}/remove",
            headers=key_headers,
            json={"expected_version": 1},
        ),
        team_env.client.get("/api/v1/team/permissions", headers=headers_a),
        team_env.client.patch(
            "/api/v1/team/permissions",
            headers=key_headers,
            json={"role": "staff", "permission": "team:view_activity", "granted": True},
        ),
    ]
    for res in retired_calls:
        assert res.status_code == 410
        assert res.headers.get("cache-control") == "no-store"
        body = res.json()
        assert body["error"]["code"] == "WORKSPACE_UNAVAILABLE"
        assert body["request_id"]

    async with team_env.session_factory() as session:
        audit_count_after = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM audit_logs"))).scalar() or 0
        )
        inv_count_after = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM team_invitations"))).scalar() or 0
        )
        mem_count_after = int(
            (await session.execute(sa.text("SELECT COUNT(*) FROM workspace_memberships"))).scalar()
            or 0
        )
    assert audit_count_after == audit_count_before
    assert inv_count_after == inv_count_before
    assert mem_count_after == mem_count_before

    act_a = team_env.client.get("/api/v1/team/activity", headers=headers_a)
    assert act_a.status_code == 200
    assert act_a.headers.get("cache-control") == "no-store"
    payload_a = act_a.json()["data"]
    assert payload_a["total"] == 2
    assert {item["id"] for item in payload_a["items"]} == {str(audit_a1), str(audit_a2)}

    act_a_paged = team_env.client.get("/api/v1/team/activity?limit=1&offset=1", headers=headers_a)
    assert act_a_paged.status_code == 200
    assert act_a_paged.headers.get("cache-control") == "no-store"
    assert len(act_a_paged.json()["data"]["items"]) == 1
    assert act_a_paged.json()["data"]["total"] == 2

    act_b = team_env.client.get(
        "/api/v1/team/activity", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert act_b.status_code == 200
    assert act_b.headers.get("cache-control") == "no-store"
    items_b = act_b.json()["data"]["items"]
    assert [item["id"] for item in items_b] == [str(audit_b)]
    assert items_b[0]["details"] is None

    for forbidden_token in (
        ws_admin_token,
        multi_token,
        staff_token,
    ):
        res = team_env.client.get(
            "/api/v1/team/activity",
            headers={"Authorization": f"Bearer {forbidden_token}"},
        )
        assert res.status_code == 403
        assert res.headers.get("cache-control") == "no-store"
        assert res.json()["error"]["code"] == "FORBIDDEN"

    for auth_rejected_token in (
        admin_token,
        revoked_token,
        inactive_tenant_token,
        mismatched_tenant_token,
    ):
        rejected = team_env.client.get(
            "/api/v1/team/activity",
            headers={"Authorization": f"Bearer {auth_rejected_token}"},
        )
        assert rejected.status_code == 401
        assert rejected.headers.get("cache-control") == "no-store"
        assert rejected.json()["error"]["code"] == "UNAUTHORIZED"

    unauth = team_env.client.get("/api/v1/team/activity")
    assert unauth.status_code == 401
    assert unauth.headers.get("cache-control") == "no-store"
    assert unauth.json()["error"]["code"] == "UNAUTHORIZED"

    invalid_query = team_env.client.get("/api/v1/team/activity?limit=-1", headers=headers_a)
    assert invalid_query.status_code == 422
    assert invalid_query.headers.get("cache-control") == "no-store"
    assert invalid_query.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_list_activity_sets_tenant_context_and_clears_on_commit_and_rollback(
    team_env: TeamEnv,
) -> None:
    tenant_id, user_id, _ = await _seed_actor(
        team_env, role="user", membership_role="user", with_ownership=True
    )
    await _seed_audit(team_env, tenant_id=tenant_id, user_id=user_id, action="team.invited.v1")

    observed: list[tuple[str, int]] = []
    should_fail = False

    class SpyOwnershipRepo(BusinessOwnershipRepository):
        async def set_tenant_context(self, session: AsyncSession, tid: uuid.UUID) -> None:
            await super().set_tenant_context(session, tid)
            val = (
                await session.execute(sa.text("SELECT current_setting('app.tenant_id', true)"))
            ).scalar()
            pid = int((await session.execute(sa.text("SELECT pg_backend_pid()"))).scalar() or 0)
            observed.append((str(val or ""), pid))
            if should_fail:
                raise ForbiddenError("Simulated rollback")

    pooled_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": team_env.schema}},
    )
    pooled_factory = async_sessionmaker(pooled_engine, class_=AsyncSession, expire_on_commit=False)
    service = TeamService(
        settings=get_settings(),
        session_factory=pooled_factory,
        ownership_repo=SpyOwnershipRepo(),
    )
    identity = Identity(
        user_id=user_id,
        tenant_id=tenant_id,
        email="owner@example.test",
        role="user",
        session_id=uuid.uuid4(),
    )
    try:
        result = await service.list_activity(identity=identity, limit=20, offset=0)
        assert result.total == 1
        assert observed[0][0] == str(tenant_id)
        async with pooled_factory() as check_session:
            after_commit = (
                await check_session.execute(
                    sa.text("SELECT current_setting('app.tenant_id', true)")
                )
            ).scalar()
            pid_after_commit = int(
                (await check_session.execute(sa.text("SELECT pg_backend_pid()"))).scalar() or 0
            )
        assert not after_commit
        assert pid_after_commit == observed[0][1]

        should_fail = True
        with pytest.raises(ForbiddenError):
            await service.list_activity(identity=identity, limit=20, offset=0)
        async with pooled_factory() as check_session:
            after_rollback = (
                await check_session.execute(
                    sa.text("SELECT current_setting('app.tenant_id', true)")
                )
            ).scalar()
            pid_after_rollback = int(
                (await check_session.execute(sa.text("SELECT pg_backend_pid()"))).scalar() or 0
            )
        assert not after_rollback
        assert pid_after_rollback == observed[1][1]
    finally:
        await pooled_engine.dispose()
