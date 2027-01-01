from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.approval.domain import (
    APPROVAL_APPROVED_EVENT,
    APPROVAL_DENIED_AUDIT_EVENT,
    APPROVAL_REPLAYED_AUDIT_EVENT,
    APPROVAL_REVISION_EVENT,
    compute_payload_hash,
)
from oxii.modules.approval.models import ApprovalRequest
from oxii.modules.approval.schemas import DecideApprovalRequest
from oxii.modules.approval.service import ApprovalService
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_fg22_"


@dataclass
class Actor:
    identity: Identity
    token: str


@dataclass
class ApprovalEnv:
    app: Any
    engine: sa.Engine
    admin_engine: sa.Engine
    schema: str
    session_factory: async_sessionmaker[AsyncSession]
    service: ApprovalService

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()


@pytest.fixture
def apr_env() -> Iterator[ApprovalEnv]:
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
    service = ApprovalService(session_factory=session_factory)
    try:
        yield ApprovalEnv(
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


async def _create_tenant(env: ApprovalEnv, name: str = "Bisnis APR") -> Tenant:
    async with env.session_factory() as session, session.begin():
        tenant = Tenant(name=name, slug=f"apr-{uuid.uuid4().hex[:12]}")
        session.add(tenant)
        await session.flush()
        return tenant


async def _create_actor(
    env: ApprovalEnv,
    tenant_id: uuid.UUID,
    *,
    role: str = "owner",
    token_role: str | None = None,
    user_status: str = "active",
    membership_role: str | None = None,
    with_membership: bool = True,
    session_age_minutes: int = 0,
) -> Actor:
    settings = get_settings()
    async with env.session_factory() as session, session.begin():
        user = User(
            tenant_id=tenant_id,
            email=f"apr-{uuid.uuid4().hex[:10]}@oxii.test",
            password_hash="not-used-in-token-test",
            role=role,
            status=user_status,
        )
        session.add(user)
        await session.flush()
        if with_membership:
            session.add(
                WorkspaceMembership(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    role=membership_role or role,
                    status="active",
                )
            )
        auth_session = AuthSession(
            user_id=user.id,
            tenant_id=tenant_id,
            created_at=datetime.now(UTC) - timedelta(minutes=session_age_minutes),
            expires_at=datetime.now(UTC) + timedelta(hours=2),
        )
        session.add(auth_session)
        await session.flush()
        eff_token_role = token_role or role
        identity = Identity(
            user_id=user.id,
            tenant_id=tenant_id,
            role=eff_token_role,
            session_id=auth_session.id,
            email=user.email,
        )
        token = create_session_token(
            user_id=user.id,
            tenant_id=tenant_id,
            email=user.email,
            role=eff_token_role,
            secret=settings.session_secret_value,
            ttl_seconds=settings.session_ttl_seconds,
            session_id=auth_session.id,
        )
        return Actor(identity=identity, token=token)


async def _seed_request(
    env: ApprovalEnv,
    tenant_id: uuid.UUID,
    *,
    risk_level: str = "medium",
    reauth_required: bool = False,
    status: str = "pending",
    proposed_by: str = "ai_copilot",
    estimated_cost_amount: Decimal = Decimal("250000"),
    expires_delta: timedelta = timedelta(hours=1),
    payload: dict[str, Any] | None = None,
) -> ApprovalRequest:
    ownership = BusinessOwnershipRepository()
    body = payload or {"action": "update_price", "sku": "SKU-001", "new_price": 75000}
    digest = compute_payload_hash(body)
    async with env.session_factory() as session, session.begin():
        await ownership.set_tenant_context(session, tenant_id)
        item = ApprovalRequest(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            action_type="price_update",
            title="Perubahan harga SKU-001",
            summary="AI mengusulkan kenaikan harga ke Rp75.000",
            risk_level=risk_level,
            estimated_cost_amount=estimated_cost_amount,
            currency="IDR",
            evidence={"margin_delta": "+4%"},
            payload=body,
            payload_version=1,
            payload_hash=digest,
            policy_version="v1",
            status=status,
            version=1,
            proposed_by=proposed_by,
            expires_at=datetime.now(UTC) + expires_delta,
            reauth_required=reauth_required,
        )
        session.add(item)
        await session.flush()
        return item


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
async def test_get_approvals_filters_pagination_and_excludes_expired(
    apr_env: ApprovalEnv,
) -> None:
    tenant_a = await _create_tenant(apr_env, "List A")
    tenant_b = await _create_tenant(apr_env, "List B")
    owner_a = await _create_actor(apr_env, tenant_a.id)
    await _seed_request(apr_env, tenant_a.id, expires_delta=timedelta(hours=1))
    expired_req = await _seed_request(apr_env, tenant_a.id, expires_delta=timedelta(minutes=-10))
    ttl_capped_req = await _seed_request(apr_env, tenant_a.id, expires_delta=timedelta(hours=10))
    async with apr_env.session_factory() as session, session.begin():
        capped_row = await session.get(ApprovalRequest, ttl_capped_req.id)
        assert capped_row is not None
        capped_row.created_at = datetime.now(UTC) - timedelta(hours=25)
    approved_past = await _seed_request(
        apr_env, tenant_a.id, status="approved", expires_delta=timedelta(minutes=-5)
    )
    await _seed_request(apr_env, tenant_b.id, expires_delta=timedelta(hours=1))

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        listed = await client.get(
            "/api/v1/approval?status=pending&limit=10&offset=0",
            headers=_headers(owner_a),
        )
        assert listed.status_code == 200
        assert listed.headers["cache-control"] == "no-store"
        data = listed.json()["data"]
        assert data["total"] == 1
        assert data["pending_count"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["tenant_id"] == str(tenant_a.id)

        expired_list = await client.get(
            "/api/v1/approval?status=expired&limit=10&offset=0",
            headers=_headers(owner_a),
        )
        assert expired_list.status_code == 200
        expired_ids = {row["id"] for row in expired_list.json()["data"]["items"]}
        assert expired_ids == {str(expired_req.id), str(ttl_capped_req.id)}

        terminal_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(approved_past.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": approved_past.payload_hash,
                "policy_version": "v1",
            },
        )
        assert terminal_resp.status_code == 409
        assert "already approved" in terminal_resp.json()["error"]["message"]

        capped_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(ttl_capped_req.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": ttl_capped_req.payload_hash,
                "policy_version": "v1",
            },
        )
        assert capped_resp.status_code == 409
        assert "expired" in capped_resp.json()["error"]["message"]


@pytest.mark.asyncio
async def test_bdd_apr_001_and_010_server_reauth_and_idempotency_audit(
    apr_env: ApprovalEnv,
) -> None:
    tenant = await _create_tenant(apr_env)
    stale_owner = await _create_actor(apr_env, tenant.id, session_age_minutes=30)
    req = await _seed_request(apr_env, tenant.id, risk_level="high", reauth_required=True)

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        forged = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(stale_owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(req.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": req.payload_hash,
                "policy_version": "v1",
                "reauthenticated_at": datetime.now(UTC).isoformat(),
            },
        )
        assert forged.status_code == 422

        stale_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(stale_owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(req.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": req.payload_hash,
                "policy_version": "v1",
            },
        )
        assert stale_resp.status_code == 403
        assert stale_resp.headers["cache-control"] == "no-store"

        fresh_settings = get_settings()
        async with apr_env.session_factory() as session, session.begin():
            fresh_sess = AuthSession(
                user_id=stale_owner.identity.user_id,
                tenant_id=tenant.id,
                created_at=datetime.now(UTC),
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
            session.add(fresh_sess)
            await session.flush()
            fresh_token = create_session_token(
                user_id=stale_owner.identity.user_id,
                tenant_id=tenant.id,
                email=stale_owner.identity.email,
                role="owner",
                secret=fresh_settings.session_secret_value,
                ttl_seconds=fresh_settings.session_ttl_seconds,
                session_id=fresh_sess.id,
            )
            fresh_actor = Actor(identity=stale_owner.identity, token=fresh_token)

        idem_key = str(uuid.uuid4())
        corr_id = f"req-apr-{uuid.uuid4().hex[:12]}"
        payload = {
            "approval_id": str(req.id),
            "decision": "approved",
            "expected_version": 1,
            "payload_version": 1,
            "payload_hash": req.payload_hash,
            "policy_version": "v1",
            "reason": "Margin aman",
        }
        approved = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(fresh_actor, idempotency_key=idem_key, request_id=corr_id),
            json=payload,
        )
        assert approved.status_code == 200
        assert approved.headers["cache-control"] == "no-store"
        assert approved.headers["x-request-id"] == corr_id
        data = approved.json()["data"]
        assert data["status"] == "approved"
        assert data["event_name"] == APPROVAL_APPROVED_EVENT
        assert data["decision"]["outcome_status"] == "approved_pending_execution"

        replay = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(fresh_actor, idempotency_key=idem_key, request_id="req-apr-retry-01"),
            json=payload,
        )
        assert replay.status_code == 200
        assert replay.json()["data"]["replayed"] is True

        conflict = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(fresh_actor, idempotency_key=idem_key),
            json={**payload, "decision": "rejected"},
        )
        assert conflict.status_code == 409

        lookup = await client.get(
            f"/api/v1/approval/requests/{corr_id}",
            headers=_headers(fresh_actor),
        )
        assert lookup.status_code == 200
        assert lookup.json()["data"]["found"] is True

    assert (
        apr_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev",
            ev=APPROVAL_REPLAYED_AUDIT_EVENT,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_bdd_apr_002_003_011_self_approval_and_persisted_denial_audit(
    apr_env: ApprovalEnv,
) -> None:
    tenant_a = await _create_tenant(apr_env, "APR A")
    tenant_b = await _create_tenant(apr_env, "APR B")
    owner_a = await _create_actor(apr_env, tenant_a.id, role="owner")
    owner_b = await _create_actor(apr_env, tenant_b.id, role="owner")
    admin_upper = await _create_actor(apr_env, tenant_a.id, role="ADMIN", with_membership=False)
    forged_role = await _create_actor(
        apr_env, tenant_a.id, role="owner", token_role="agent", membership_role="owner"
    )
    suspended = await _create_actor(apr_env, tenant_a.id, role="owner", user_status="suspended")
    req_a = await _seed_request(apr_env, tenant_a.id)
    self_req = await _seed_request(apr_env, tenant_a.id, proposed_by=str(owner_a.identity.user_id))

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        body = {
            "approval_id": str(req_a.id),
            "decision": "approved",
            "expected_version": 1,
            "payload_version": 1,
            "payload_hash": req_a.payload_hash,
            "policy_version": "v1",
        }
        other_user = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_b, idempotency_key=str(uuid.uuid4())),
            json=body,
        )
        assert other_user.status_code == 403

        platform_admin = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(admin_upper, idempotency_key=str(uuid.uuid4())),
            json=body,
        )
        assert platform_admin.status_code in {401, 403}

        bad_token_role = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(forged_role, idempotency_key=str(uuid.uuid4())),
            json=body,
        )
        assert bad_token_role.status_code == 403

        self_approve = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(self_req.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": self_req.payload_hash,
                "policy_version": "v1",
            },
        )
        assert self_approve.status_code == 403

        non_owner_rev = await client.post(
            f"/api/v1/approvals/{req_a.id}/revision",
            headers=_headers(owner_b, idempotency_key=str(uuid.uuid4())),
            json={
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": req_a.payload_hash,
                "reason": "Bukan pemilik",
            },
        )
        assert non_owner_rev.status_code == 403

    with pytest.raises(ForbiddenError):
        await apr_env.service.submit_decision(
            identity=suspended.identity,
            body=DecideApprovalRequest(
                approval_id=req_a.id,
                decision="approved",
                expected_version=1,
                payload_version=1,
                payload_hash=req_a.payload_hash,
                policy_version="v1",
            ),
            idempotency_key=str(uuid.uuid4()),
            correlation_id="req-susp-audit-01",
        )

    assert (
        apr_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev AND user_id = :uid",
            ev=APPROVAL_DENIED_AUDIT_EVENT,
            uid=suspended.identity.user_id,
        )
        == 1
    )
    assert (
        apr_env.scalar("SELECT status FROM approval_requests WHERE id = :id", id=req_a.id)
        == "pending"
    )


@pytest.mark.asyncio
async def test_bdd_apr_004_008_009_expired_tampered_canceled_audit(apr_env: ApprovalEnv) -> None:
    tenant = await _create_tenant(apr_env)
    owner = await _create_actor(apr_env, tenant.id)
    expired = await _seed_request(apr_env, tenant.id, expires_delta=timedelta(minutes=-5))
    canceled = await _seed_request(apr_env, tenant.id, status="canceled")
    tampered = await _seed_request(apr_env, tenant.id)

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        exp_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(expired.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": expired.payload_hash,
                "policy_version": "v1",
            },
        )
        assert exp_resp.status_code == 409

        cancel_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(canceled.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": canceled.payload_hash,
                "policy_version": "v1",
            },
        )
        assert cancel_resp.status_code == 409

        cancel_rev_resp = await client.post(
            f"/api/v1/approvals/{canceled.id}/revision",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": canceled.payload_hash,
                "reason": "Coba revisi usulan batal",
            },
        )
        assert cancel_rev_resp.status_code == 409

        mismatch_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(tampered.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": "0" * 64,
                "policy_version": "v1",
            },
        )
        assert mismatch_resp.status_code == 409

    assert (
        apr_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev AND resource_id = :rid "
            "AND metadata ? 'payload_version' AND metadata ? 'request_version'",
            ev=APPROVAL_DENIED_AUDIT_EVENT,
            rid=str(canceled.id),
        )
        == 2
    )
    assert (
        apr_env.scalar(
            "SELECT count(*) FROM pg_constraint c "
            "JOIN pg_namespace n ON n.oid = c.connamespace "
            "WHERE n.nspname = :schema AND c.conname = "
            "'fk_approval_requests_last_decision_id_approval_decisions'",
            schema=apr_env.schema,
        )
        == 1
    )
    assert (
        apr_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :ev",
            ev=APPROVAL_APPROVED_EVENT,
        )
        == 0
    )


@pytest.mark.asyncio
async def test_bdd_apr_005_006_and_007_concurrency_and_revision(apr_env: ApprovalEnv) -> None:
    tenant = await _create_tenant(apr_env)
    owner = await _create_actor(apr_env, tenant.id)
    race_req = await _seed_request(apr_env, tenant.id)
    rev_req = await _seed_request(apr_env, tenant.id)
    exp_req = await _seed_request(apr_env, tenant.id, expires_delta=timedelta(minutes=-1))

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r1, r2 = await asyncio.gather(
            client.post(
                "/api/v1/approval/requests",
                headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
                json={
                    "approval_id": str(race_req.id),
                    "decision": "approved",
                    "expected_version": 1,
                    "payload_version": 1,
                    "payload_hash": race_req.payload_hash,
                    "policy_version": "v1",
                },
            ),
            client.post(
                "/api/v1/approval/requests",
                headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
                json={
                    "approval_id": str(race_req.id),
                    "decision": "rejected",
                    "expected_version": 1,
                    "payload_version": 1,
                    "payload_hash": race_req.payload_hash,
                    "policy_version": "v1",
                },
            ),
        )
        assert sorted([r1.status_code, r2.status_code]) == [200, 409]

        rev_ok = await client.post(
            f"/api/v1/approvals/{rev_req.id}/revision",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": rev_req.payload_hash,
                "reason": "Bukti biaya perlu dilengkapi",
            },
        )
        assert rev_ok.status_code == 200
        assert rev_ok.json()["data"]["status"] == "revision_requested"
        assert rev_ok.json()["data"]["event_name"] == APPROVAL_REVISION_EVENT

        rev_exp = await client.post(
            f"/api/v1/approvals/{exp_req.id}/revision",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": exp_req.payload_hash,
                "reason": "Sudah lewat waktu",
            },
        )
        assert rev_exp.status_code == 409


@pytest.mark.asyncio
async def test_rls_enforces_crud_and_with_check_for_restricted_role(
    apr_env: ApprovalEnv,
) -> None:
    tenant_a = await _create_tenant(apr_env, "RLS A")
    tenant_b = await _create_tenant(apr_env, "RLS B")
    owner_a = await _create_actor(apr_env, tenant_a.id)
    owner_b = await _create_actor(apr_env, tenant_b.id)
    req_a = await _seed_request(apr_env, tenant_a.id)
    req_b = await _seed_request(apr_env, tenant_b.id)

    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(req_a.id),
                "decision": "approved",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": req_a.payload_hash,
                "policy_version": "v1",
            },
        )
        await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner_b, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(req_b.id),
                "decision": "rejected",
                "expected_version": 1,
                "payload_version": 1,
                "payload_hash": req_b.payload_hash,
                "policy_version": "v1",
            },
        )

    role_name = f"oxii_apr_rls_{uuid.uuid4().hex[:8]}"
    with apr_env.admin_engine.begin() as conn:
        conn.execute(sa.text(f'CREATE ROLE "{role_name}" NOLOGIN NOBYPASSRLS'))
        conn.execute(sa.text(f'GRANT USAGE ON SCHEMA "{apr_env.schema}" TO "{role_name}"'))
        conn.execute(
            sa.text(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "
                f'"{apr_env.schema}" TO "{role_name}"'
            )
        )
    try:
        with apr_env.engine.connect() as conn:
            conn.execute(sa.text(f'SET LOCAL ROLE "{role_name}"'))
            assert conn.execute(sa.text("SELECT count(*) FROM approval_requests")).scalar() == 0
            assert conn.execute(sa.text("SELECT count(*) FROM approval_decisions")).scalar() == 0
            assert (
                conn.execute(sa.text("SELECT count(*) FROM approval_idempotency_records")).scalar()
                == 0
            )
            conn.execute(
                sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                {"tid": str(tenant_a.id)},
            )
            assert conn.execute(sa.text("SELECT count(*) FROM approval_requests")).scalar() == 1
            assert conn.execute(sa.text("SELECT count(*) FROM approval_decisions")).scalar() == 1
            assert (
                conn.execute(sa.text("SELECT count(*) FROM approval_idempotency_records")).scalar()
                == 1
            )
            upd = conn.execute(
                sa.text("UPDATE approval_requests SET title = 'hacked' WHERE id = :id"),
                {"id": req_b.id},
            )
            assert upd.rowcount == 0
            dele = conn.execute(
                sa.text("DELETE FROM approval_decisions WHERE tenant_id = :tid"),
                {"tid": tenant_b.id},
            )
            assert dele.rowcount == 0
            with pytest.raises(ProgrammingError):
                conn.execute(
                    sa.text(
                        "INSERT INTO approval_requests "
                        "(id, tenant_id, action_type, title, summary, risk_level, payload, "
                        "payload_version, payload_hash, policy_version, expires_at) "
                        "VALUES (:id, :tid, 'x', 'x', 'x', 'low', '{}'::jsonb, 1, :h, 'v1', now())"
                    ),
                    {"id": uuid.uuid4(), "tid": tenant_b.id, "h": "0" * 64},
                )
            conn.rollback()
        with apr_env.engine.connect() as conn:
            forced = conn.execute(
                sa.text(
                    "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = :schema AND c.relname IN "
                    "('approval_requests', 'approval_decisions', 'approval_idempotency_records') "
                    "AND c.relforcerowsecurity"
                ),
                {"schema": apr_env.schema},
            ).scalar()
            assert forced == 3
    finally:
        with apr_env.admin_engine.begin() as conn:
            conn.execute(
                sa.text(
                    "REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "
                    f'"{apr_env.schema}" FROM "{role_name}"'
                )
            )
            conn.execute(sa.text(f'REVOKE USAGE ON SCHEMA "{apr_env.schema}" FROM "{role_name}"'))
            conn.execute(sa.text(f'DROP ROLE IF EXISTS "{role_name}"'))


@pytest.mark.asyncio
async def test_set_tenant_context_clears_on_pooled_commit_and_rollback(
    apr_env: ApprovalEnv,
) -> None:
    tenant = await _create_tenant(apr_env)
    ownership = BusinessOwnershipRepository()
    pooled = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": apr_env.schema}},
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


@pytest.mark.asyncio
async def test_bdd_apr_001_version_changed_during_review_has_no_partial_effect(
    apr_env: ApprovalEnv,
) -> None:
    tenant = await _create_tenant(apr_env)
    owner = await _create_actor(apr_env, tenant.id)
    req = await _seed_request(apr_env, tenant.id)
    pending = await _seed_request(apr_env, tenant.id)

    decide_body = {
        "approval_id": str(req.id),
        "decision": "approved",
        "expected_version": 1,
        "payload_version": 1,
        "payload_hash": req.payload_hash,
        "policy_version": "v1",
    }
    transport = ASGITransport(app=apr_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        ok_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json=decide_body,
        )
        assert ok_resp.status_code == 200, ok_resp.text
        assert ok_resp.json()["data"]["status"] == "approved"

        stale_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json=decide_body,
        )
        assert stale_resp.status_code == 409
        assert stale_resp.json()["error"]["code"] == "VERSION_CONFLICT"

        wrong_version_resp = await client.post(
            "/api/v1/approval/requests",
            headers=_headers(owner, idempotency_key=str(uuid.uuid4())),
            json={
                "approval_id": str(pending.id),
                "decision": "approved",
                "expected_version": 99,
                "payload_version": 1,
                "payload_hash": pending.payload_hash,
                "policy_version": "v1",
            },
        )
        assert wrong_version_resp.status_code == 409
        assert wrong_version_resp.json()["error"]["code"] == "VERSION_CONFLICT"

    assert (
        apr_env.scalar(
            "SELECT count(*) FROM approval_decisions WHERE tenant_id = :tid", tid=tenant.id
        )
        == 1
    )
    assert (
        apr_env.scalar(
            "SELECT status || ':' || version FROM approval_requests WHERE id = :rid",
            rid=req.id,
        )
        == "approved:2"
    )
    assert (
        apr_env.scalar(
            "SELECT status || ':' || version FROM approval_requests WHERE id = :rid",
            rid=pending.id,
        )
        == "pending:1"
    )
    assert (
        apr_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE tenant_id = :tid AND action = :ev",
            tid=tenant.id,
            ev=APPROVAL_APPROVED_EVENT,
        )
        == 1
    )
