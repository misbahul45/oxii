from __future__ import annotations

import asyncio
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
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.automation_policy.domain import (
    POLICY_ACTIVATED_EVENT,
    POLICY_ACTIVE_EVENT,
    POLICY_DRAFT_EVENT,
)
from oxii.modules.automation_policy.service import AutomationPolicyService
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_fg34_"


@dataclass
class Actor:
    identity: Identity
    token: str


@dataclass
class PolicyEnv:
    app: Any
    engine: sa.Engine
    admin_engine: sa.Engine
    schema: str
    session_factory: async_sessionmaker[AsyncSession]
    service: AutomationPolicyService

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()


@pytest.fixture
def policy_env() -> Iterator[PolicyEnv]:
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
    probe = sa.create_engine(
        direct.set(drivername="postgresql+psycopg"),
        connect_args={"options": f"-csearch_path={schema}"},
    )
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    service = AutomationPolicyService(session_factory=session_factory)
    try:
        yield PolicyEnv(
            app=app,
            engine=probe,
            admin_engine=admin,
            schema=schema,
            session_factory=session_factory,
            service=service,
        )
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


async def _create_tenant(env: PolicyEnv, name: str = "Bisnis Utama") -> Tenant:
    async with env.session_factory() as session, session.begin():
        tenant = Tenant(name=name, slug=f"pol-{uuid.uuid4().hex[:12]}")
        session.add(tenant)
        await session.flush()
        return tenant


async def _create_actor(
    env: PolicyEnv,
    tenant_id: uuid.UUID,
    *,
    role: str = "owner",
    membership_role: str | None = None,
    membership_status: str = "active",
    with_membership: bool = True,
) -> Actor:
    settings = get_settings()
    async with env.session_factory() as session, session.begin():
        user = User(
            tenant_id=tenant_id,
            email=f"pol-{uuid.uuid4().hex[:10]}@oxii.test",
            password_hash="not-used-in-token-test",
            role=role,
            status="active",
        )
        session.add(user)
        await session.flush()
        if with_membership:
            session.add(
                WorkspaceMembership(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    role=membership_role or role,
                    status=membership_status,
                )
            )
        auth_session = AuthSession(
            user_id=user.id,
            tenant_id=tenant_id,
            expires_at=datetime.now(UTC) + timedelta(hours=2),
        )
        session.add(auth_session)
        await session.flush()
        identity = Identity(
            user_id=user.id,
            tenant_id=tenant_id,
            role=role,
            session_id=auth_session.id,
            email=user.email,
        )
        token = create_session_token(
            user_id=user.id,
            tenant_id=tenant_id,
            email=user.email,
            role=role,
            secret=settings.session_secret_value,
            ttl_seconds=settings.session_ttl_seconds,
            session_id=auth_session.id,
        )
        return Actor(identity=identity, token=token)


def _headers(
    actor: Actor,
    *,
    idempotency_key: str | None = None,
    request_id: str | None = None,
) -> dict[str, str]:
    result = {"Authorization": f"Bearer {actor.token}"}
    if idempotency_key is not None:
        result["Idempotency-Key"] = idempotency_key
    if request_id is not None:
        result["x-request-id"] = request_id
    return result


@pytest.mark.asyncio
async def test_policy_create_draft_activate_and_preserve_provenance(policy_env: PolicyEnv) -> None:
    tenant = await _create_tenant(policy_env)
    actor = await _create_actor(policy_env, tenant.id)

    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        req_id_1 = f"req-pol-{uuid.uuid4().hex[:12]}"
        first = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4()), request_id=req_id_1),
            json={
                "spending_limit_amount": "5000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
                "max_actions_per_day": 15,
                "activate_immediately": True,
                "reason": "Batas awal",
            },
        )
        assert first.status_code == 200
        assert first.headers["cache-control"] == "no-store"
        assert first.headers["x-request-id"] == req_id_1
        first_data = first.json()["data"]
        assert first_data["policy"]["version"] == 1
        assert first_data["event_name"] == POLICY_ACTIVE_EVENT
        assert first_data["revision"]["status"] == "active"
        assert first_data["revision"]["revision_number"] == 1
        policy_id = first_data["policy"]["id"]
        first_revision_id = first_data["revision"]["id"]

        draft_req_id = f"req-draft-{uuid.uuid4().hex[:12]}"
        draft_resp = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4()), request_id=draft_req_id),
            json={
                "spending_limit_amount": "12000000",
                "requires_approval_above": "3000000",
                "currency": "IDR",
                "max_actions_per_day": 30,
                "activate_immediately": False,
                "expected_version": first_data["policy"]["version"],
                "reason": "Draf revisi dua",
            },
        )
        assert draft_resp.status_code == 200
        draft_data = draft_resp.json()["data"]
        assert draft_data["policy"]["version"] == 2
        assert draft_data["revision"]["status"] == "draft"
        draft_revision_id = draft_data["revision"]["id"]

        act_req_id = f"req-act-{uuid.uuid4().hex[:12]}"
        activate_resp = await client.post(
            f"/api/v1/automation/policies/{policy_id}/activate",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4()), request_id=act_req_id),
            json={
                "revision_id": draft_revision_id,
                "expected_version": draft_data["policy"]["version"],
                "reason": "Aktivasi revisi dua",
            },
        )
        assert activate_resp.status_code == 200
        assert activate_resp.headers["cache-control"] == "no-store"
        act_data = activate_resp.json()["data"]
        assert act_data["policy"]["version"] == 3
        assert act_data["event_name"] == POLICY_ACTIVATED_EVENT
        assert act_data["revision"]["status"] == "active"
        assert act_data["revision"]["correlation_id"] == draft_req_id
        assert act_data["revision"]["event_name"] == POLICY_DRAFT_EVENT
        assert act_data["previous_active_version_id"] == first_revision_id

        overview = await client.get(
            "/api/v1/automation-policy?limit=10&offset=0",
            headers=_headers(actor),
        )
        assert overview.status_code == 200
        ov_data = overview.json()["data"]
        assert ov_data["total"] == 2
        assert ov_data["active_version"]["id"] == draft_revision_id
        by_id = {row["id"]: row for row in ov_data["items"]}
        assert by_id[first_revision_id]["status"] == "superseded"
        assert by_id[first_revision_id]["superseded_at"] is not None

        lookup_initial = await client.get(
            f"/api/v1/automation-policy/requests/{req_id_1}",
            headers=_headers(actor),
        )
        assert lookup_initial.status_code == 200
        assert lookup_initial.json()["data"]["found"] is True

        lookup_draft = await client.get(
            f"/api/v1/automation-policy/requests/{draft_req_id}",
            headers=_headers(actor),
        )
        assert lookup_draft.status_code == 200
        assert lookup_draft.json()["data"]["found"] is True
        assert lookup_draft.json()["data"]["revision"]["id"] == draft_revision_id

        lookup_act = await client.get(
            f"/api/v1/automation-policy/requests/{act_req_id}",
            headers=_headers(actor),
        )
        assert lookup_act.status_code == 200
        assert lookup_act.json()["data"]["found"] is True
        act_rev = lookup_act.json()["data"]["revision"]
        assert act_rev["id"] == draft_revision_id
        assert act_rev["correlation_id"] == draft_req_id
        assert act_rev["activation_correlation_id"] == act_req_id

    assert (
        policy_env.scalar(
            "SELECT count(*) FROM pg_constraint c "
            "JOIN pg_namespace n ON n.oid = c.connamespace "
            "WHERE n.nspname = :schema AND c.conname = "
            "'fk_automation_policies_active_version_id_policy_versions'",
            schema=policy_env.schema,
        )
        == 1
    )

    assert (
        policy_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev",
            ev=POLICY_ACTIVE_EVENT,
        )
        == 1
    )
    assert (
        policy_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev",
            ev=POLICY_DRAFT_EVENT,
        )
        == 1
    )
    assert (
        policy_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev",
            ev=POLICY_ACTIVATED_EVENT,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_invalid_thresholds_and_nul_bytes_return_422_no_store(policy_env: PolicyEnv) -> None:
    tenant = await _create_tenant(policy_env)
    actor = await _create_actor(policy_env, tenant.id)

    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for bad_payload in (
            {"spending_limit_amount": "-100", "requires_approval_above": "0"},
            {"spending_limit_amount": "-0.004", "requires_approval_above": "0"},
            {"spending_limit_amount": "1e100", "requires_approval_above": "0"},
            {
                "spending_limit_amount": "1000",
                "requires_approval_above": "500",
                "reason": "bad\x00nul",
            },
            {
                "spending_limit_amount": "1000",
                "requires_approval_above": "500",
                "name": "bad\x00name",
            },
        ):
            resp = await client.post(
                "/api/v1/automation-policy/requests",
                headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
                json={**bad_payload, "currency": "IDR"},
            )
            assert resp.status_code == 422
            assert resp.headers["cache-control"] == "no-store"

    assert policy_env.scalar("SELECT count(*) FROM automation_policies") == 0
    assert policy_env.scalar("SELECT count(*) FROM policy_versions") == 0


@pytest.mark.asyncio
async def test_idempotency_replay_conflict_and_version_conflict(policy_env: PolicyEnv) -> None:
    tenant = await _create_tenant(policy_env)
    actor = await _create_actor(policy_env, tenant.id)
    idem_key = str(uuid.uuid4())
    payload = {
        "spending_limit_amount": "8000000",
        "requires_approval_above": "2000000",
        "currency": "IDR",
        "max_actions_per_day": 10,
        "activate_immediately": True,
    }

    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=idem_key, request_id="req-idem-first-01"),
            json=payload,
        )
        assert first.status_code == 200
        replay = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=idem_key, request_id="req-idem-retry-02"),
            json=payload,
        )
        assert replay.status_code == 200
        assert replay.json()["data"]["replayed"] is True

        conflict = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=idem_key),
            json={**payload, "spending_limit_amount": "9000000"},
        )
        assert conflict.status_code == 409
        assert conflict.headers["cache-control"] == "no-store"

        missing_version = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json=payload,
        )
        assert missing_version.status_code == 409

        stale = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={**payload, "expected_version": 99},
        )
        assert stale.status_code == 409

    assert policy_env.scalar("SELECT count(*) FROM policy_versions") == 1


@pytest.mark.asyncio
async def test_auth_runs_before_validation_and_quarantine_persists(
    policy_env: PolicyEnv,
) -> None:
    tenant_a = await _create_tenant(policy_env, "Bisnis A")
    tenant_b = await _create_tenant(policy_env, "Bisnis B")
    owner_a = await _create_actor(policy_env, tenant_a.id, role="owner")
    owner_b = await _create_actor(policy_env, tenant_b.id, role="owner")
    admin_upper = await _create_actor(policy_env, tenant_a.id, role="ADMIN", with_membership=False)
    staff = await _create_actor(
        policy_env, tenant_a.id, role="member", membership_role="member", with_membership=True
    )
    tenant_c = await _create_tenant(policy_env, "Bisnis C")
    tenant_d = await _create_tenant(policy_env, "Bisnis D")
    conflict_owner = await _create_actor(
        policy_env, tenant_c.id, role="owner", with_membership=True
    )
    async with policy_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=tenant_d.id,
                user_id=conflict_owner.identity.user_id,
                role="owner",
                status="active",
            )
        )

    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        unauth = await client.get("/api/v1/automation-policy")
        assert unauth.status_code == 401
        assert unauth.headers["cache-control"] == "no-store"

        bad_admin = await client.get("/api/v1/automation-policy", headers=_headers(admin_upper))
        assert bad_admin.status_code in {401, 403}
        assert bad_admin.headers["cache-control"] == "no-store"

        staff_bad_payload = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(staff, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "-999",
                "requires_approval_above": "0",
                "currency": "IDR",
            },
        )
        assert staff_bad_payload.status_code == 403
        assert staff_bad_payload.headers["cache-control"] == "no-store"

        conflict_denied = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(conflict_owner, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "5000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
            },
        )
        assert conflict_denied.status_code == 403
        assert conflict_denied.headers["cache-control"] == "no-store"
        quarantine_rows = policy_env.scalar(
            "SELECT count(*) FROM business_ownership_conflicts "
            "WHERE user_id = :uid AND status = 'quarantined'",
            uid=conflict_owner.identity.user_id,
        )
        assert quarantine_rows == 1

        created_a = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "5000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
            },
        )
        assert created_a.status_code == 200
        policy_a_id = created_a.json()["data"]["policy"]["id"]
        revision_a_id = created_a.json()["data"]["revision"]["id"]

        cross_activate = await client.post(
            f"/api/v1/automation/policies/{policy_a_id}/activate",
            headers=_headers(owner_b, idempotency_key=str(uuid.uuid4())),
            json={"revision_id": revision_a_id, "expected_version": 1},
        )
        assert cross_activate.status_code == 404
        assert cross_activate.headers["cache-control"] == "no-store"


@pytest.mark.asyncio
async def test_partial_unique_index_enforces_single_active_revision(
    policy_env: PolicyEnv,
) -> None:
    tenant = await _create_tenant(policy_env)
    actor = await _create_actor(policy_env, tenant.id)
    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "3000000",
                "requires_approval_above": "500000",
                "currency": "IDR",
            },
        )
        assert resp.status_code == 200
        policy_id = uuid.UUID(resp.json()["data"]["policy"]["id"])

    with pytest.raises(IntegrityError), policy_env.engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO policy_versions ("
                "id, tenant_id, policy_id, revision_number, status, "
                "spending_limit_amount, currency, requires_approval_above, "
                "max_actions_per_day, emergency_stop, event_name, correlation_id"
                ") VALUES ("
                ":id, :tid, :pid, 99, 'active', 1000, 'IDR', 500, 10, false, 'ev', 'corr'"
                ")"
            ),
            {"id": uuid.uuid4(), "tid": tenant.id, "pid": policy_id},
        )


@pytest.mark.asyncio
async def test_concurrent_activation_leaves_single_active_revision(
    policy_env: PolicyEnv,
) -> None:
    tenant = await _create_tenant(policy_env)
    actor = await _create_actor(policy_env, tenant.id)
    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "4000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
                "activate_immediately": True,
            },
        )
        policy_id = first.json()["data"]["policy"]["id"]
        draft_a = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "6000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
                "activate_immediately": False,
                "expected_version": first.json()["data"]["policy"]["version"],
            },
        )
        draft_b = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={
                "spending_limit_amount": "7000000",
                "requires_approval_above": "1000000",
                "currency": "IDR",
                "activate_immediately": False,
                "expected_version": draft_a.json()["data"]["policy"]["version"],
            },
        )
        version = draft_b.json()["data"]["policy"]["version"]
        rev_a = draft_a.json()["data"]["revision"]["id"]
        rev_b = draft_b.json()["data"]["revision"]["id"]

        r1, r2 = await asyncio.gather(
            client.post(
                f"/api/v1/automation/policies/{policy_id}/activate",
                headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
                json={"revision_id": rev_a, "expected_version": version},
            ),
            client.post(
                f"/api/v1/automation/policies/{policy_id}/activate",
                headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
                json={"revision_id": rev_b, "expected_version": version},
            ),
        )
        assert sorted([r1.status_code, r2.status_code]) == [200, 409]

    assert (
        policy_env.scalar(
            "SELECT count(*) FROM policy_versions WHERE policy_id = :pid AND status = 'active'",
            pid=uuid.UUID(policy_id),
        )
        == 1
    )


@pytest.mark.asyncio
async def test_rls_enforces_crud_and_with_check_for_restricted_role(
    policy_env: PolicyEnv,
) -> None:
    tenant_a = await _create_tenant(policy_env, "RLS A")
    tenant_b = await _create_tenant(policy_env, "RLS B")
    actor_a = await _create_actor(policy_env, tenant_a.id)
    actor_b = await _create_actor(policy_env, tenant_b.id)
    transport = ASGITransport(app=policy_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_a = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor_a, idempotency_key=str(uuid.uuid4())),
            json={"spending_limit_amount": "1000000", "requires_approval_above": "100000"},
        )
        res_b = await client.post(
            "/api/v1/automation-policy/requests",
            headers=_headers(actor_b, idempotency_key=str(uuid.uuid4())),
            json={"spending_limit_amount": "2000000", "requires_approval_above": "200000"},
        )
        policy_b_id = uuid.UUID(res_b.json()["data"]["policy"]["id"])
        rev_b_id = uuid.UUID(res_b.json()["data"]["revision"]["id"])
        assert res_a.status_code == 200

    role_name = f"oxii_pol_rls_{uuid.uuid4().hex[:8]}"
    with policy_env.admin_engine.begin() as conn:
        conn.execute(sa.text(f'CREATE ROLE "{role_name}" NOLOGIN NOBYPASSRLS'))
        conn.execute(sa.text(f'GRANT USAGE ON SCHEMA "{policy_env.schema}" TO "{role_name}"'))
        conn.execute(
            sa.text(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "
                f'"{policy_env.schema}" TO "{role_name}"'
            )
        )
    try:
        with policy_env.engine.connect() as conn:
            conn.execute(sa.text(f'SET LOCAL ROLE "{role_name}"'))
            assert conn.execute(sa.text("SELECT count(*) FROM automation_policies")).scalar() == 0
            assert conn.execute(sa.text("SELECT count(*) FROM policy_versions")).scalar() == 0
            assert (
                conn.execute(sa.text("SELECT count(*) FROM policy_idempotency_records")).scalar()
                == 0
            )
            conn.execute(
                sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                {"tid": str(tenant_a.id)},
            )
            assert conn.execute(sa.text("SELECT count(*) FROM automation_policies")).scalar() == 1
            assert conn.execute(sa.text("SELECT count(*) FROM policy_versions")).scalar() == 1
            assert (
                conn.execute(sa.text("SELECT count(*) FROM policy_idempotency_records")).scalar()
                == 1
            )
            upd = conn.execute(
                sa.text("UPDATE automation_policies SET name = 'hacked' WHERE id = :id"),
                {"id": policy_b_id},
            )
            assert upd.rowcount == 0
            dele = conn.execute(
                sa.text("DELETE FROM policy_versions WHERE id = :id"),
                {"id": rev_b_id},
            )
            assert dele.rowcount == 0
            with pytest.raises(ProgrammingError):
                conn.execute(
                    sa.text(
                        "INSERT INTO automation_policies "
                        "(id, tenant_id, policy_key, name, version) "
                        "VALUES (:id, :tid, 'evil', 'evil', 1)"
                    ),
                    {"id": uuid.uuid4(), "tid": tenant_b.id},
                )
            conn.rollback()
        with policy_env.engine.connect() as conn:
            forced = conn.execute(
                sa.text(
                    "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = :schema AND c.relname IN "
                    "('automation_policies', 'policy_versions', 'policy_idempotency_records') "
                    "AND c.relforcerowsecurity"
                ),
                {"schema": policy_env.schema},
            ).scalar()
            assert forced == 3
    finally:
        with policy_env.admin_engine.begin() as conn:
            conn.execute(
                sa.text(
                    "REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "
                    f'"{policy_env.schema}" FROM "{role_name}"'
                )
            )
            conn.execute(
                sa.text(f'REVOKE USAGE ON SCHEMA "{policy_env.schema}" FROM "{role_name}"')
            )
            conn.execute(sa.text(f'DROP ROLE IF EXISTS "{role_name}"'))


@pytest.mark.asyncio
async def test_set_tenant_context_clears_on_pooled_commit_and_rollback(
    policy_env: PolicyEnv,
) -> None:
    tenant = await _create_tenant(policy_env)
    ownership = BusinessOwnershipRepository()
    pooled = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": policy_env.schema}},
    )
    sf = async_sessionmaker(pooled, class_=AsyncSession, expire_on_commit=False)
    try:
        async with sf() as session, session.begin():
            pid_1 = await session.scalar(sa.text("SELECT pg_backend_pid()"))
            await ownership.set_tenant_context(session, tenant.id)
            assert await session.scalar(
                sa.text("SELECT current_setting('app.tenant_id', true)")
            ) == str(tenant.id)
        async with sf() as session, session.begin():
            pid_2 = await session.scalar(sa.text("SELECT pg_backend_pid()"))
            assert pid_2 == pid_1
            assert await session.scalar(
                sa.text("SELECT current_setting('app.tenant_id', true)")
            ) in (None, "")
            await ownership.set_tenant_context(session, tenant.id)
            await session.rollback()
        async with sf() as session, session.begin():
            pid_3 = await session.scalar(sa.text("SELECT pg_backend_pid()"))
            assert pid_3 == pid_1
            assert await session.scalar(
                sa.text("SELECT current_setting('app.tenant_id', true)")
            ) in (None, "")
    finally:
        await pooled.dispose()
