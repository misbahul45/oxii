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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import AppError, ErrorCode, ForbiddenError
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.settings_security.domain import (
    GRANT_EVENT,
    REVOKE_AI_EVENT,
    REVOKE_OPTIONAL_EVENT,
    ConsentDecision,
    ConsentPurpose,
)
from oxii.modules.settings_security.ports import SqlConsentEnforcementGate
from oxii.modules.settings_security.schemas import (
    GrantConsentRequest,
    RevokeAiConsentRequest,
    RevokeConsentRequest,
)
from oxii.modules.settings_security.service import SettingsSecurityService
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_fg36_"


@dataclass
class Actor:
    identity: Identity
    token: str


@dataclass
class ConsentEnv:
    app: Any
    engine: sa.Engine
    session_factory: async_sessionmaker[AsyncSession]
    service: SettingsSecurityService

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
def consent_env() -> Iterator[ConsentEnv]:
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
    service = SettingsSecurityService(session_factory=session_factory)
    try:
        yield ConsentEnv(
            app=app,
            engine=probe,
            session_factory=session_factory,
            service=service,
        )
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


async def _create_tenant(env: ConsentEnv, name: str = "Workspace") -> Tenant:
    async with env.session_factory() as session, session.begin():
        tenant = Tenant(name=name, slug=f"ws-{uuid.uuid4().hex[:12]}")
        session.add(tenant)
        await session.flush()
        return tenant


async def _create_actor(
    env: ConsentEnv,
    *,
    tenant_id: uuid.UUID,
    db_role: str,
    membership_status: str | None = "active",
    token_role: str | None = None,
    user_tenant_id: uuid.UUID | None = None,
) -> Actor:
    now = datetime.now(UTC)
    email = f"{uuid.uuid4().hex}@example.test"
    async with env.session_factory() as session, session.begin():
        user = User(
            tenant_id=user_tenant_id or tenant_id,
            email=email,
            role=db_role,
            password_hash="unused",
            email_verified_at=now,
        )
        session.add(user)
        await session.flush()
        if membership_status is not None:
            session.add(
                WorkspaceMembership(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    role=db_role,
                    status=membership_status,
                )
            )
        auth_session = AuthSession(
            user_id=user.id,
            tenant_id=tenant_id,
            expires_at=now + timedelta(hours=2),
        )
        session.add(auth_session)
        await session.flush()
        effective_token_role = token_role if token_role is not None else db_role
        token = create_session_token(
            user_id=user.id,
            tenant_id=tenant_id,
            email=email,
            role=effective_token_role,
            session_id=auth_session.id,
            secret=get_settings().session_secret_value,
            ttl_seconds=3600,
        )
        identity = Identity(
            user_id=user.id,
            tenant_id=tenant_id,
            email=email,
            role=effective_token_role,
            source="session",
            session_id=auth_session.id,
        )
        return Actor(identity=identity, token=token)


def _headers(
    actor: Actor, *, key: str | None = None, request_id: str | None = None
) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {actor.token}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    if request_id is not None:
        headers["x-request-id"] = request_id
    return headers


def _counts(env: ConsentEnv, tenant_id: uuid.UUID | None = None) -> dict[str, int]:
    if tenant_id is None:
        return {
            "states": int(env.scalar("SELECT COUNT(*) FROM consent_states")),
            "records": int(env.scalar("SELECT COUNT(*) FROM consent_records")),
            "idempotency": int(env.scalar("SELECT COUNT(*) FROM consent_idempotency_records")),
            "audits": int(
                env.scalar("SELECT COUNT(*) FROM audit_logs WHERE resource_type = 'consent_record'")
            ),
        }
    return {
        "states": int(
            env.scalar(
                "SELECT COUNT(*) FROM consent_states WHERE tenant_id = :tid",
                tid=tenant_id,
            )
        ),
        "records": int(
            env.scalar(
                "SELECT COUNT(*) FROM consent_records WHERE tenant_id = :tid",
                tid=tenant_id,
            )
        ),
        "idempotency": int(
            env.scalar(
                "SELECT COUNT(*) FROM consent_idempotency_records WHERE tenant_id = :tid",
                tid=tenant_id,
            )
        ),
        "audits": int(
            env.scalar(
                "SELECT COUNT(*) FROM audit_logs "
                "WHERE tenant_id = :tid AND resource_type = 'consent_record'",
                tid=tenant_id,
            )
        ),
    }


def _assert_audit_entry(
    row: dict[str, Any],
    *,
    user_id: uuid.UUID,
    resource_id: str,
    action: str,
    purpose: str,
    decision: str,
    policy_version: str,
    version: int,
    actor_role: str,
    correlation_id: str,
) -> None:
    assert row["user_id"] == user_id
    assert row["resource_id"] == resource_id
    assert row["action"] == action
    details = row["metadata"]
    assert details == {
        "purpose": purpose,
        "decision": decision,
        "policy_version": policy_version,
        "version": version,
        "actor_role": actor_role,
        "correlation_id": correlation_id,
    }
    assert "reason" not in details


async def test_bdd_sec_001_owner_and_admin_revoke_optional_processing_consent(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    admin_tenant = await _create_tenant(consent_env, "Admin Tenant")
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    admin = await _create_actor(consent_env, tenant_id=admin_tenant.id, db_role="admin")

    owner_req_id = str(uuid.uuid4())
    admin_req_id = str(uuid.uuid4())
    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        owner_resp = await client.post(
            "/api/v1/settings-security/requests",
            json={
                "purpose": "optional_analytics",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "  Quarterly privacy review  ",
            },
            headers=_headers(owner, key=str(uuid.uuid4()), request_id=owner_req_id),
        )
        assert owner_resp.status_code == 200, owner_resp.text
        owner_data = owner_resp.json()["data"]
        assert owner_resp.json()["request_id"] == owner_req_id
        assert owner_data["purpose"] == "optional_analytics"
        assert owner_data["decision"] == "revoked"
        assert owner_data["version"] == 2
        assert owner_data["event_name"] == REVOKE_OPTIONAL_EVENT
        assert owner_data["correlation_id"] == owner_req_id
        assert owner_data["withdrawn_at"] is not None
        assert owner_data["replayed"] is False

        admin_resp = await client.post(
            "/api/v1/settings-security/requests",
            json={
                "purpose": "optional_marketing_insights",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "Stop marketing profiling",
            },
            headers=_headers(admin, key=str(uuid.uuid4()), request_id=admin_req_id),
        )
        assert admin_resp.status_code == 403, admin_resp.text

        overview_resp = await client.get(
            "/api/v1/settings-security/consents",
            headers=_headers(owner),
        )
        assert overview_resp.status_code == 200
        overview = overview_resp.json()["data"]
        assert overview["can_manage_consent"] is True
        items = {item["purpose"]: item for item in overview["items"]}
        assert len(items) == 5
        assert items["optional_analytics"]["decision"] == "revoked"
        assert items["optional_analytics"]["version"] == 2
        assert items["optional_analytics"]["withdrawn_at"] is not None
        assert items["optional_marketing_insights"]["decision"] == "granted"
        assert items["optional_marketing_insights"]["version"] == 1
        assert items["optional_product_telemetry"]["decision"] == "granted"
        assert items["optional_product_telemetry"]["version"] == 1
        assert len(overview["history"]) == 1

        limit_one = await client.get(
            "/api/v1/settings-security/consents",
            params={"limit": 1},
            headers=_headers(owner),
        )
        assert limit_one.status_code == 200
        assert len(limit_one.json()["data"]["history"]) == 1

        assert (
            await client.get(
                "/api/v1/settings-security/consents",
                params={"limit": 0},
                headers=_headers(owner),
            )
        ).status_code == 422
        assert (
            await client.get(
                "/api/v1/settings-security/consents",
                params={"limit": 101},
                headers=_headers(owner),
            )
        ).status_code == 422

    assert _counts(consent_env, tenant.id) == {
        "states": 1,
        "records": 1,
        "idempotency": 1,
        "audits": 1,
    }
    assert _counts(consent_env, admin_tenant.id) == {
        "states": 0,
        "records": 0,
        "idempotency": 0,
        "audits": 0,
    }
    analytics_record = consent_env.rows(
        "SELECT * FROM consent_records WHERE tenant_id = :tid AND purpose = 'optional_analytics'",
        tid=tenant.id,
    )
    assert len(analytics_record) == 1
    assert analytics_record[0]["reason"] == "Quarterly privacy review"
    assert analytics_record[0]["withdrawn_at"] is not None

    audit_rows = {
        row["metadata"]["purpose"]: row
        for row in consent_env.rows(
            "SELECT user_id, resource_id, action, metadata FROM audit_logs "
            "WHERE tenant_id IN (:tid, :aid) AND resource_type = 'consent_record'",
            tid=tenant.id,
            aid=admin_tenant.id,
        )
    }
    assert set(audit_rows.keys()) == {"optional_analytics"}
    _assert_audit_entry(
        audit_rows["optional_analytics"],
        user_id=owner.identity.user_id,
        resource_id=owner_data["consent_id"],
        action=REVOKE_OPTIONAL_EVENT,
        purpose="optional_analytics",
        decision="revoked",
        policy_version="2026-01",
        version=2,
        actor_role="owner",
        correlation_id=owner_req_id,
    )


async def test_bdd_sec_002_unknown_and_non_ai_purposes_fail_before_any_db_write(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        unknown_resp = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "unknown_purpose", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert unknown_resp.status_code == 422
        assert unknown_resp.json()["error"]["code"] == "VALIDATION_ERROR"

        for non_ai in (
            "optional_analytics",
            "optional_product_telemetry",
            "optional_marketing_insights",
        ):
            non_ai_resp = await client.post(
                "/api/v1/settings/consent/revoke",
                json={"purpose": non_ai, "expected_version": 1},
                headers=_headers(owner, key=str(uuid.uuid4())),
            )
            assert non_ai_resp.status_code == 422
            assert non_ai_resp.json()["error"]["code"] == "VALIDATION_ERROR"

        unknown_ai_resp = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "nonexistent_ai", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert unknown_ai_resp.status_code == 422

        unknown_grant = await client.post(
            "/api/v1/settings-security/consents/not_real/grant",
            json={"expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert unknown_grant.status_code == 422

        unknown_gate = await client.get(
            "/api/v1/settings-security/consents/not_real/enforcement",
            headers=_headers(owner),
        )
        assert unknown_gate.status_code == 422

    assert _counts(consent_env, tenant.id) == {
        "states": 0,
        "records": 0,
        "idempotency": 0,
        "audits": 0,
    }


async def test_bdd_sec_003_unauthorized_actors_and_cross_tenant_isolation(
    consent_env: ConsentEnv,
) -> None:
    tenant_a = await _create_tenant(consent_env, "Tenant A")
    tenant_b = await _create_tenant(consent_env, "Tenant B")

    owner_a = await _create_actor(consent_env, tenant_id=tenant_a.id, db_role="owner")
    owner_b = await _create_actor(consent_env, tenant_id=tenant_b.id, db_role="owner")
    member_a = await _create_actor(consent_env, tenant_id=tenant_a.id, db_role="member")
    staff_a = await _create_actor(consent_env, tenant_id=tenant_a.id, db_role="staff")
    revoked_owner_a = await _create_actor(
        consent_env, tenant_id=tenant_a.id, db_role="owner", membership_status="revoked"
    )
    revoked_admin_a = await _create_actor(
        consent_env, tenant_id=tenant_a.id, db_role="admin", membership_status="revoked"
    )
    missing_member_same_home = await _create_actor(
        consent_env,
        tenant_id=tenant_a.id,
        db_role="owner",
        membership_status=None,
        user_tenant_id=tenant_a.id,
    )

    corr_a = str(uuid.uuid4())
    gate = SqlConsentEnforcementGate()
    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        for actor in (member_a, staff_a, missing_member_same_home):
            revoke_resp = await client.post(
                "/api/v1/settings-security/requests",
                json={"purpose": "optional_analytics", "expected_version": 1},
                headers=_headers(actor, key=str(uuid.uuid4())),
            )
            assert revoke_resp.status_code == 403
            assert revoke_resp.json()["error"]["code"] == "FORBIDDEN"

            grant_resp = await client.post(
                "/api/v1/settings-security/consents/optional_analytics/grant",
                json={"expected_version": 1},
                headers=_headers(actor, key=str(uuid.uuid4())),
            )
            assert grant_resp.status_code == 403
            assert grant_resp.json()["error"]["code"] == "FORBIDDEN"

        for actor in (revoked_owner_a, revoked_admin_a):
            assert (
                await client.post(
                    "/api/v1/settings-security/requests",
                    json={"purpose": "optional_analytics", "expected_version": 1},
                    headers=_headers(actor, key=str(uuid.uuid4())),
                )
            ).status_code == 401
            assert (
                await client.get("/api/v1/settings-security/consents", headers=_headers(actor))
            ).status_code == 401

        assert (
            await client.get(
                "/api/v1/settings-security/consents",
                headers=_headers(missing_member_same_home),
            )
        ).status_code == 403
        assert (
            await client.get(
                "/api/v1/settings-security/consents/optional_analytics/enforcement",
                headers=_headers(missing_member_same_home),
            )
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/settings-security/requests/{corr_a}",
                headers=_headers(missing_member_same_home),
            )
        ).status_code == 403

        member_overview = await client.get(
            "/api/v1/settings-security/consents",
            headers=_headers(member_a),
        )
        assert member_overview.status_code == 403

        committed = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1},
            headers=_headers(owner_a, key=str(uuid.uuid4()), request_id=corr_a),
        )
        assert committed.status_code == 200

        ai_revoked_a = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(owner_a, key=str(uuid.uuid4())),
        )
        assert ai_revoked_a.status_code == 200

        tenant_b_enforcement = await client.get(
            "/api/v1/settings-security/consents/optional_ai_processing/enforcement",
            headers=_headers(owner_b),
        )
        assert tenant_b_enforcement.status_code == 200
        assert tenant_b_enforcement.json()["data"]["allowed"] is True
        assert tenant_b_enforcement.json()["data"]["decision"] == "granted"
        assert tenant_b_enforcement.json()["data"]["tenant_id"] == str(tenant_b.id)

        async with consent_env.session_factory() as session:
            gate_a = await gate.check_consent(
                session, tenant_id=tenant_a.id, purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING
            )
            gate_b = await gate.check_consent(
                session, tenant_id=tenant_b.id, purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING
            )
            assert gate_a.allowed is False
            assert gate_b.allowed is True

        tenant_b_overview = await client.get(
            "/api/v1/settings-security/consents",
            headers=_headers(owner_b),
        )
        assert tenant_b_overview.status_code == 200
        b_items = {item["purpose"]: item for item in tenant_b_overview.json()["data"]["items"]}
        assert b_items["optional_analytics"]["decision"] == "granted"
        assert b_items["optional_ai_processing"]["decision"] == "granted"
        assert tenant_b_overview.json()["data"]["history"] == []

        tenant_b_lookup = await client.get(
            f"/api/v1/settings-security/requests/{corr_a}",
            headers=_headers(owner_b),
        )
        assert tenant_b_lookup.status_code == 200
        assert tenant_b_lookup.json()["data"] == {"found": False, "record": None}

        shared_key = str(uuid.uuid4())
        tenant_b_revoke = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1},
            headers=_headers(owner_b, key=shared_key),
        )
        assert tenant_b_revoke.status_code == 200
        assert tenant_b_revoke.json()["data"]["tenant_id"] == str(tenant_b.id)

        tenant_a_same_key = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_product_telemetry", "expected_version": 1},
            headers=_headers(owner_a, key=shared_key),
        )
        assert tenant_a_same_key.status_code == 200
        assert tenant_a_same_key.json()["data"]["tenant_id"] == str(tenant_a.id)
        assert tenant_a_same_key.json()["data"]["replayed"] is False

        tenant_b_ai_revoke = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(owner_b, key=shared_key),
        )
        assert tenant_b_ai_revoke.status_code == 200
        assert tenant_b_ai_revoke.json()["data"]["tenant_id"] == str(tenant_b.id)

        unauth = await client.get("/api/v1/settings-security/consents")
        assert unauth.status_code == 401

    for forbidden_actor in (revoked_owner_a, revoked_admin_a, missing_member_same_home):
        with pytest.raises(ForbiddenError):
            await consent_env.service.get_overview(identity=forbidden_actor.identity)
        with pytest.raises(ForbiddenError):
            await consent_env.service.check_enforcement(
                identity=forbidden_actor.identity, purpose_raw="optional_analytics"
            )
        with pytest.raises(ForbiddenError):
            await consent_env.service.lookup_request(
                identity=forbidden_actor.identity, request_id=corr_a
            )
        with pytest.raises(ForbiddenError):
            await consent_env.service.revoke_optional_consent(
                identity=forbidden_actor.identity,
                body=RevokeConsentRequest(purpose="optional_analytics", expected_version=1),
                idempotency_key=str(uuid.uuid4()),
                correlation_id=str(uuid.uuid4()),
            )


async def test_bdd_sec_004_idempotent_replay_conflict_and_cross_operation_scoping(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    idem_key = str(uuid.uuid4())
    first_req_id = str(uuid.uuid4())
    replay_req_id = str(uuid.uuid4())
    payload = {
        "purpose": "optional_product_telemetry",
        "expected_version": 1,
        "policy_version": "2026-01",
        "reason": "   ",
    }

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        first = await client.post(
            "/api/v1/settings-security/requests",
            json=payload,
            headers=_headers(owner, key=idem_key, request_id=first_req_id),
        )
        assert first.status_code == 200
        first_data = first.json()["data"]
        assert first_data["replayed"] is False

        replay = await client.post(
            "/api/v1/settings-security/requests",
            json={**payload, "reason": None},
            headers=_headers(owner, key=idem_key, request_id=replay_req_id),
        )
        assert replay.status_code == 200
        replay_data = replay.json()["data"]
        assert replay.json()["request_id"] == replay_req_id
        assert replay_data["replayed"] is True
        assert replay_data["consent_id"] == first_data["consent_id"]
        assert replay_data["correlation_id"] == first_req_id
        assert replay_data["version"] == 2

        changed_reason = await client.post(
            "/api/v1/settings-security/requests",
            json={**payload, "reason": "Different reason"},
            headers=_headers(owner, key=idem_key, request_id=str(uuid.uuid4())),
        )
        assert changed_reason.status_code == 409
        assert changed_reason.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        changed_purpose = await client.post(
            "/api/v1/settings-security/requests",
            json={**payload, "purpose": "optional_analytics"},
            headers=_headers(owner, key=idem_key, request_id=str(uuid.uuid4())),
        )
        assert changed_purpose.status_code == 409
        assert changed_purpose.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        changed_policy = await client.post(
            "/api/v1/settings-security/requests",
            json={**payload, "policy_version": "2026-02"},
            headers=_headers(owner, key=idem_key, request_id=str(uuid.uuid4())),
        )
        assert changed_policy.status_code == 409
        assert changed_policy.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        ai_same_key = await client.post(
            "/api/v1/settings/consent/revoke",
            json={
                "purpose": "optional_ai_processing",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "Pause AI",
            },
            headers=_headers(owner, key=idem_key),
        )
        assert ai_same_key.status_code == 200
        assert ai_same_key.json()["data"]["replayed"] is False

        ai_replay = await client.post(
            "/api/v1/settings/consent/revoke",
            json={
                "purpose": "optional_ai_processing",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "Pause AI",
            },
            headers=_headers(owner, key=idem_key, request_id=str(uuid.uuid4())),
        )
        assert ai_replay.status_code == 200
        assert ai_replay.json()["data"]["replayed"] is True

        ai_conflict = await client.post(
            "/api/v1/settings/consent/revoke",
            json={
                "purpose": "optional_ai_processing",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "Changed AI reason",
            },
            headers=_headers(owner, key=idem_key),
        )
        assert ai_conflict.status_code == 409
        assert ai_conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        grant_same_key = await client.post(
            "/api/v1/settings-security/consents/optional_product_telemetry/grant",
            json={"expected_version": 2, "policy_version": "2026-01", "reason": "Restore"},
            headers=_headers(owner, key=idem_key),
        )
        assert grant_same_key.status_code == 200
        assert grant_same_key.json()["data"]["replayed"] is False

        grant_replay = await client.post(
            "/api/v1/settings-security/consents/optional_product_telemetry/grant",
            json={"expected_version": 2, "policy_version": "2026-01", "reason": "Restore"},
            headers=_headers(owner, key=idem_key, request_id=str(uuid.uuid4())),
        )
        assert grant_replay.status_code == 200
        assert grant_replay.json()["data"]["replayed"] is True

        grant_conflict = await client.post(
            "/api/v1/settings-security/consents/optional_product_telemetry/grant",
            json={"expected_version": 2, "policy_version": "2026-01", "reason": "Different"},
            headers=_headers(owner, key=idem_key),
        )
        assert grant_conflict.status_code == 409
        assert grant_conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    assert _counts(consent_env, tenant.id) == {
        "states": 2,
        "records": 3,
        "idempotency": 3,
        "audits": 3,
    }


async def test_bdd_sec_005_ai_consent_revoke_enforcement_gate_and_restore(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    gate = SqlConsentEnforcementGate()
    revoke_req_id = str(uuid.uuid4())
    grant_req_id = str(uuid.uuid4())

    async with consent_env.session_factory() as session:
        initial = await gate.check_consent(
            session, tenant_id=tenant.id, purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING
        )
        assert initial.allowed is True
        assert initial.decision is ConsentDecision.GRANTED
        assert initial.version == 1
        assert initial.withdrawn_at is None

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        revoke_resp = await client.post(
            "/api/v1/settings/consent/revoke",
            json={
                "purpose": "optional_ai_processing",
                "expected_version": 1,
                "policy_version": "2026-01",
                "reason": "Pause AI processing",
            },
            headers=_headers(owner, key=str(uuid.uuid4()), request_id=revoke_req_id),
        )
        assert revoke_resp.status_code == 200, revoke_resp.text
        revoked = revoke_resp.json()["data"]
        assert revoked["decision"] == "revoked"
        assert revoked["version"] == 2
        assert revoked["event_name"] == REVOKE_AI_EVENT
        assert revoked["withdrawn_at"] is not None

        gate_revoked_resp = await client.get(
            "/api/v1/settings-security/consents/optional_ai_processing/enforcement",
            headers=_headers(owner),
        )
        assert gate_revoked_resp.status_code == 200
        gate_revoked = gate_revoked_resp.json()["data"]
        assert gate_revoked["allowed"] is False
        assert gate_revoked["decision"] == "revoked"
        assert gate_revoked["version"] == 2
        assert gate_revoked["withdrawn_at"] is not None

        async with consent_env.session_factory() as session:
            sql_revoked = await gate.check_consent(
                session, tenant_id=tenant.id, purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING
            )
            assert sql_revoked.allowed is False
            assert sql_revoked.decision is ConsentDecision.REVOKED
            assert sql_revoked.version == 2
            assert sql_revoked.withdrawn_at is not None

        grant_resp = await client.post(
            "/api/v1/settings-security/consents/optional_ai_processing/grant",
            json={
                "expected_version": 2,
                "policy_version": "2026-01",
                "reason": "Re-enable AI processing",
            },
            headers=_headers(owner, key=str(uuid.uuid4()), request_id=grant_req_id),
        )
        assert grant_resp.status_code == 200, grant_resp.text
        granted = grant_resp.json()["data"]
        assert granted["decision"] == "granted"
        assert granted["version"] == 3
        assert granted["event_name"] == GRANT_EVENT
        assert granted["withdrawn_at"] is None

        gate_restored_resp = await client.get(
            "/api/v1/settings-security/consents/optional_ai_processing/enforcement",
            headers=_headers(owner),
        )
        assert gate_restored_resp.status_code == 200
        gate_restored = gate_restored_resp.json()["data"]
        assert gate_restored["allowed"] is True
        assert gate_restored["decision"] == "granted"
        assert gate_restored["version"] == 3
        assert gate_restored["withdrawn_at"] is None

        training_revoke = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_training", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert training_revoke.status_code == 200
        assert training_revoke.json()["data"]["event_name"] == REVOKE_AI_EVENT

        training_blocked = await client.get(
            "/api/v1/settings-security/consents/optional_ai_training/enforcement",
            headers=_headers(owner),
        )
        assert training_blocked.status_code == 200
        assert training_blocked.json()["data"]["allowed"] is False

        training_grant = await client.post(
            "/api/v1/settings-security/consents/optional_ai_training/grant",
            json={"expected_version": 2},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert training_grant.status_code == 200

        training_allowed = await client.get(
            "/api/v1/settings-security/consents/optional_ai_training/enforcement",
            headers=_headers(owner),
        )
        assert training_allowed.status_code == 200
        assert training_allowed.json()["data"]["allowed"] is True

    history_rows = consent_env.rows(
        "SELECT version, decision, event_name, withdrawn_at FROM consent_records "
        "WHERE tenant_id = :tid AND purpose = 'optional_ai_processing' "
        "ORDER BY version ASC",
        tid=tenant.id,
    )
    assert len(history_rows) == 2
    assert history_rows[0]["version"] == 2
    assert history_rows[0]["decision"] == "revoked"
    assert history_rows[0]["event_name"] == REVOKE_AI_EVENT
    assert history_rows[0]["withdrawn_at"] is not None
    assert history_rows[1]["version"] == 3
    assert history_rows[1]["decision"] == "granted"
    assert history_rows[1]["event_name"] == GRANT_EVENT
    assert history_rows[1]["withdrawn_at"] is None

    audit_rows = {
        row["action"]: row
        for row in consent_env.rows(
            "SELECT user_id, resource_id, action, metadata FROM audit_logs "
            "WHERE tenant_id = :tid AND resource_type = 'consent_record' "
            "AND metadata->>'purpose' = 'optional_ai_processing'",
            tid=tenant.id,
        )
    }
    _assert_audit_entry(
        audit_rows[REVOKE_AI_EVENT],
        user_id=owner.identity.user_id,
        resource_id=revoked["consent_id"],
        action=REVOKE_AI_EVENT,
        purpose="optional_ai_processing",
        decision="revoked",
        policy_version="2026-01",
        version=2,
        actor_role="owner",
        correlation_id=revoke_req_id,
    )
    _assert_audit_entry(
        audit_rows[GRANT_EVENT],
        user_id=owner.identity.user_id,
        resource_id=granted["consent_id"],
        action=GRANT_EVENT,
        purpose="optional_ai_processing",
        decision="granted",
        policy_version="2026-01",
        version=3,
        actor_role="owner",
        correlation_id=grant_req_id,
    )


async def test_bdd_sec_006_unauthorized_and_forged_jwt_role_cannot_revoke_ai_consent(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    member = await _create_actor(consent_env, tenant_id=tenant.id, db_role="member")
    forged_owner = await _create_actor(
        consent_env,
        tenant_id=tenant.id,
        db_role="member",
        token_role="owner",
    )
    revoked_admin = await _create_actor(
        consent_env, tenant_id=tenant.id, db_role="admin", membership_status="revoked"
    )

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        member_resp = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(member, key=str(uuid.uuid4())),
        )
        assert member_resp.status_code == 403
        assert member_resp.json()["error"]["code"] == "FORBIDDEN"

        forged_resp = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(forged_owner, key=str(uuid.uuid4())),
        )
        assert forged_resp.status_code == 403
        assert forged_resp.json()["error"]["code"] == "FORBIDDEN"

        revoked_http = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(revoked_admin, key=str(uuid.uuid4())),
        )
        assert revoked_http.status_code == 401

    with pytest.raises(ForbiddenError):
        await consent_env.service.revoke_ai_consent(
            identity=revoked_admin.identity,
            body=RevokeAiConsentRequest(purpose="optional_ai_processing", expected_version=1),
            idempotency_key=str(uuid.uuid4()),
            correlation_id=str(uuid.uuid4()),
        )

    gate = SqlConsentEnforcementGate()
    async with consent_env.session_factory() as session:
        decision = await gate.check_consent(
            session, tenant_id=tenant.id, purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING
        )
        assert decision.allowed is True
        assert decision.decision is ConsentDecision.GRANTED
    assert _counts(consent_env, tenant.id) == {
        "states": 0,
        "records": 0,
        "idempotency": 0,
        "audits": 0,
    }


async def test_twenty_worker_concurrent_revoke_race_allows_exactly_one_winner(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")

    async def attempt() -> int:
        async with AsyncClient(
            transport=ASGITransport(app=consent_env.app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/settings-security/requests",
                json={
                    "purpose": "optional_analytics",
                    "expected_version": 1,
                    "policy_version": "2026-01",
                },
                headers=_headers(owner, key=str(uuid.uuid4()), request_id=str(uuid.uuid4())),
            )
            assert resp.status_code in {200, 409}, resp.text
            if resp.status_code == 409:
                assert resp.json()["error"]["code"] == "VERSION_CONFLICT"
            return resp.status_code

    statuses = await asyncio.gather(*(attempt() for _ in range(20)))
    assert statuses.count(200) == 1
    assert statuses.count(409) == 19
    assert _counts(consent_env, tenant.id) == {
        "states": 1,
        "records": 1,
        "idempotency": 1,
        "audits": 1,
    }
    state = consent_env.rows(
        "SELECT version, decision FROM consent_states WHERE tenant_id = :tid",
        tid=tenant.id,
    )[0]
    assert state == {"version": 2, "decision": "revoked"}


async def test_ten_worker_same_idempotency_key_concurrent_race_replays_cleanly(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    shared_key = str(uuid.uuid4())

    async def attempt() -> tuple[int, bool]:
        async with AsyncClient(
            transport=ASGITransport(app=consent_env.app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/settings-security/requests",
                json={
                    "purpose": "optional_analytics",
                    "expected_version": 1,
                    "policy_version": "2026-01",
                    "reason": "Concurrent replay",
                },
                headers=_headers(owner, key=shared_key, request_id=str(uuid.uuid4())),
            )
            assert resp.status_code == 200, resp.text
            return resp.status_code, bool(resp.json()["data"]["replayed"])

    results = await asyncio.gather(*(attempt() for _ in range(10)))
    assert [status for status, _ in results] == [200] * 10
    replayed_flags = [replayed for _, replayed in results]
    assert replayed_flags.count(False) == 1
    assert replayed_flags.count(True) == 9
    assert _counts(consent_env, tenant.id) == {
        "states": 1,
        "records": 1,
        "idempotency": 1,
        "audits": 1,
    }


async def test_version_conflicts_and_invalid_state_transitions(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        grant_already_granted = await client.post(
            "/api/v1/settings-security/consents/optional_analytics/grant",
            json={"expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert grant_already_granted.status_code == 409
        assert grant_already_granted.json()["error"]["code"] == "VERSION_CONFLICT"

        wrong_version = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 5},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert wrong_version.status_code == 409
        assert wrong_version.json()["error"]["code"] == "VERSION_CONFLICT"

        first = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert first.status_code == 200

        stale_version = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert stale_version.status_code == 409
        assert stale_version.json()["error"]["code"] == "VERSION_CONFLICT"

        revoke_already_revoked = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 2},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert revoke_already_revoked.status_code == 409
        assert revoke_already_revoked.json()["error"]["code"] == "VERSION_CONFLICT"

        ai_first = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert ai_first.status_code == 200

        ai_stale = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 1},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert ai_stale.status_code == 409
        assert ai_stale.json()["error"]["code"] == "VERSION_CONFLICT"

        ai_already_revoked = await client.post(
            "/api/v1/settings/consent/revoke",
            json={"purpose": "optional_ai_processing", "expected_version": 2},
            headers=_headers(owner, key=str(uuid.uuid4())),
        )
        assert ai_already_revoked.status_code == 409
        assert ai_already_revoked.json()["error"]["code"] == "VERSION_CONFLICT"

    with pytest.raises(AppError) as exc_info:
        await consent_env.service.grant_consent(
            identity=owner.identity,
            purpose_raw="optional_analytics",
            body=GrantConsentRequest(expected_version=1),
            idempotency_key=str(uuid.uuid4()),
            correlation_id=str(uuid.uuid4()),
        )
    assert exc_info.value.status_code == 409


async def test_db_check_and_unique_constraints_reject_invalid_rows(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env)
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    now = datetime.now(UTC)

    invalid_states = [
        ("bad_purpose", "granted", 1, None),
        ("optional_analytics", "paused", 1, None),
        ("optional_analytics", "granted", 0, None),
        ("optional_analytics", "revoked", 2, None),
        ("optional_analytics", "granted", 1, now),
    ]
    for purpose, decision, version, withdrawn_at in invalid_states:
        with pytest.raises(IntegrityError), consent_env.engine.begin() as conn:
            conn.execute(
                sa.text(
                    "INSERT INTO consent_states "
                    "(tenant_id, purpose, policy_version, decision, version, decided_at, "
                    "withdrawn_at) "
                    "VALUES (:tid, :purpose, '2026-01', :decision, :version, :decided_at, "
                    ":withdrawn_at)"
                ),
                {
                    "tid": tenant.id,
                    "purpose": purpose,
                    "decision": decision,
                    "version": version,
                    "decided_at": now,
                    "withdrawn_at": withdrawn_at,
                },
            )

    for purpose, decision, version, withdrawn_at in invalid_states:
        with pytest.raises(IntegrityError), consent_env.engine.begin() as conn:
            conn.execute(
                sa.text(
                    "INSERT INTO consent_records "
                    "(id, tenant_id, user_id, purpose, policy_version, decision, version, "
                    "event_name, correlation_id, decided_at, withdrawn_at) "
                    "VALUES (:id, :tid, :uid, :purpose, '2026-01', :decision, :version, "
                    "'settings_security.revoked.v1', :cid, :decided_at, :withdrawn_at)"
                ),
                {
                    "id": uuid.uuid4(),
                    "tid": tenant.id,
                    "uid": owner.identity.user_id,
                    "purpose": purpose,
                    "decision": decision,
                    "version": version,
                    "cid": str(uuid.uuid4()),
                    "decided_at": now,
                    "withdrawn_at": withdrawn_at,
                },
            )

    with consent_env.engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO consent_records "
                "(id, tenant_id, user_id, purpose, policy_version, decision, version, "
                "event_name, correlation_id, decided_at, withdrawn_at) "
                "VALUES (:id, :tid, :uid, 'optional_analytics', '2026-01', 'revoked', 2, "
                "'settings_security.revoked.v1', :cid, :decided_at, :withdrawn_at)"
            ),
            {
                "id": uuid.uuid4(),
                "tid": tenant.id,
                "uid": owner.identity.user_id,
                "cid": str(uuid.uuid4()),
                "decided_at": now,
                "withdrawn_at": now,
            },
        )
    with pytest.raises(IntegrityError) as rec_exc, consent_env.engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO consent_records "
                "(id, tenant_id, user_id, purpose, policy_version, decision, version, "
                "event_name, correlation_id, decided_at, withdrawn_at) "
                "VALUES (:id, :tid, :uid, 'optional_analytics', '2026-01', 'revoked', 2, "
                "'settings_security.revoked.v1', :cid, :decided_at, :withdrawn_at)"
            ),
            {
                "id": uuid.uuid4(),
                "tid": tenant.id,
                "uid": owner.identity.user_id,
                "cid": str(uuid.uuid4()),
                "decided_at": now,
                "withdrawn_at": now,
            },
        )
    assert "uq_consent_records_tenant_purpose_version" in str(rec_exc.value)

    dup_key = str(uuid.uuid4())
    with consent_env.engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO consent_idempotency_records "
                "(tenant_id, operation, idempotency_key, request_hash, response_status, "
                "response_body, created_at) "
                "VALUES (:tid, 'consent_revoke_optional', :key, :hash, 200, '{}'::jsonb, :now)"
            ),
            {"tid": tenant.id, "key": dup_key, "hash": "a" * 64, "now": now},
        )
    with pytest.raises(IntegrityError) as pk_exc, consent_env.engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO consent_idempotency_records "
                "(tenant_id, operation, idempotency_key, request_hash, response_status, "
                "response_body, created_at) "
                "VALUES (:tid, 'consent_revoke_optional', :key, :hash, 200, '{}'::jsonb, :now)"
            ),
            {"tid": tenant.id, "key": dup_key, "hash": "b" * 64, "now": now},
        )
    assert "pk_consent_idempotency_records" in str(pk_exc.value)


async def test_request_id_lookup_and_extra_field_rejection(consent_env: ConsentEnv) -> None:
    tenant_a = await _create_tenant(consent_env, "Lookup A")
    tenant_b = await _create_tenant(consent_env, "Lookup B")
    owner_a = await _create_actor(consent_env, tenant_id=tenant_a.id, db_role="owner")
    owner_b = await _create_actor(consent_env, tenant_id=tenant_b.id, db_role="owner")
    correlation_id = f"corr-{uuid.uuid4().hex}"

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        missing_key = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1},
            headers=_headers(owner_a),
        )
        assert missing_key.status_code == 422

        for path, body in (
            (
                "/api/v1/settings-security/requests",
                {"purpose": "optional_analytics", "expected_version": 1, "unexpected": True},
            ),
            (
                "/api/v1/settings/consent/revoke",
                {"purpose": "optional_ai_processing", "expected_version": 1, "unexpected": "x"},
            ),
            (
                "/api/v1/settings-security/consents/optional_analytics/grant",
                {"expected_version": 1, "unexpected": 1},
            ),
        ):
            extra_resp = await client.post(
                path,
                json=body,
                headers=_headers(owner_a, key=str(uuid.uuid4())),
            )
            assert extra_resp.status_code == 422

        created = await client.post(
            "/api/v1/settings-security/requests",
            json={"purpose": "optional_analytics", "expected_version": 1, "reason": "Lookup test"},
            headers=_headers(owner_a, key=str(uuid.uuid4()), request_id=correlation_id),
        )
        assert created.status_code == 200
        consent_id = created.json()["data"]["consent_id"]

        found_resp = await client.get(
            f"/api/v1/settings-security/requests/{correlation_id}",
            headers=_headers(owner_a),
        )
        assert found_resp.status_code == 200
        found_data = found_resp.json()["data"]
        assert found_data["found"] is True
        assert found_data["record"]["consent_id"] == consent_id
        assert found_data["record"]["correlation_id"] == correlation_id
        assert found_data["record"]["reason"] == "Lookup test"

        unknown_resp = await client.get(
            f"/api/v1/settings-security/requests/unknown-{uuid.uuid4().hex}",
            headers=_headers(owner_a),
        )
        assert unknown_resp.status_code == 200
        assert unknown_resp.json()["data"] == {"found": False, "record": None}

        other_tenant_resp = await client.get(
            f"/api/v1/settings-security/requests/{correlation_id}",
            headers=_headers(owner_b),
        )
        assert other_tenant_resp.status_code == 200
        assert other_tenant_resp.json()["data"] == {"found": False, "record": None}

    with pytest.raises(AppError) as exc_info:
        await consent_env.service.lookup_request(identity=owner_a.identity, request_id="   ")
    assert exc_info.value.code is ErrorCode.VALIDATION_ERROR
    assert exc_info.value.status_code == 422


@pytest.mark.asyncio
async def test_adr008_user_allowed_platform_admin_and_quarantined_blocked_with_no_store(
    consent_env: ConsentEnv,
) -> None:
    user_tenant = await _create_tenant(consent_env, name="ADR008 Consent User")
    user_actor = await _create_actor(consent_env, tenant_id=user_tenant.id, db_role="user")

    admin_tenant = await _create_tenant(consent_env, name="Platform Admin Tenant")
    platform_admin = await _create_actor(consent_env, tenant_id=admin_tenant.id, db_role="ADMIN")

    staff_tenant = await _create_tenant(consent_env, name="Former Staff Tenant")
    former_staff = await _create_actor(consent_env, tenant_id=staff_tenant.id, db_role="staff")

    multi_tenant_a = await _create_tenant(consent_env, name="Multi A")
    multi_tenant_b = await _create_tenant(consent_env, name="Multi B")
    multi_owner = await _create_actor(consent_env, tenant_id=multi_tenant_a.id, db_role="owner")
    async with consent_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=multi_tenant_b.id,
                user_id=multi_owner.identity.user_id,
                role="owner",
                status="active",
            )
        )

    corr_id = f"corr-nostore-{uuid.uuid4().hex[:12]}"
    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        overview = await client.get(
            "/api/v1/settings-security/consents", headers=_headers(user_actor)
        )
        assert overview.status_code == 200
        assert overview.headers.get("cache-control") == "no-store"
        assert overview.json()["data"]["can_manage_consent"] is True

        revoke_key = str(uuid.uuid4())
        revoke_res = await client.post(
            "/api/v1/settings-security/requests",
            headers=_headers(user_actor, key=revoke_key, request_id=corr_id),
            json={"purpose": "optional_analytics", "expected_version": 1},
        )
        assert revoke_res.status_code == 200
        assert revoke_res.headers.get("cache-control") == "no-store"

        revoke_conflict = await client.post(
            "/api/v1/settings-security/requests",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"purpose": "optional_analytics", "expected_version": 1},
        )
        assert revoke_conflict.status_code == 409
        assert revoke_conflict.headers.get("cache-control") == "no-store"

        revoke_idem = await client.post(
            "/api/v1/settings-security/requests",
            headers=_headers(user_actor, key=revoke_key),
            json={"purpose": "optional_analytics", "expected_version": 1, "reason": "Mismatch"},
        )
        assert revoke_idem.status_code == 409
        assert revoke_idem.headers.get("cache-control") == "no-store"

        ai_key = str(uuid.uuid4())
        ai_ok = await client.post(
            "/api/v1/settings/consent/revoke",
            headers=_headers(user_actor, key=ai_key),
            json={"purpose": "optional_ai_processing", "expected_version": 1},
        )
        assert ai_ok.status_code == 200
        assert ai_ok.headers.get("cache-control") == "no-store"

        ai_conflict = await client.post(
            "/api/v1/settings/consent/revoke",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"purpose": "optional_ai_processing", "expected_version": 1},
        )
        assert ai_conflict.status_code == 409
        assert ai_conflict.headers.get("cache-control") == "no-store"

        ai_idem = await client.post(
            "/api/v1/settings/consent/revoke",
            headers=_headers(user_actor, key=ai_key),
            json={"purpose": "optional_ai_processing", "expected_version": 1, "reason": "Mismatch"},
        )
        assert ai_idem.status_code == 409
        assert ai_idem.headers.get("cache-control") == "no-store"

        grant_key = str(uuid.uuid4())
        grant_ok = await client.post(
            "/api/v1/settings-security/consents/optional_analytics/grant",
            headers=_headers(user_actor, key=grant_key),
            json={"expected_version": 2},
        )
        assert grant_ok.status_code == 200
        assert grant_ok.headers.get("cache-control") == "no-store"

        grant_conflict = await client.post(
            "/api/v1/settings-security/consents/optional_analytics/grant",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"expected_version": 2},
        )
        assert grant_conflict.status_code == 409
        assert grant_conflict.headers.get("cache-control") == "no-store"

        grant_idem = await client.post(
            "/api/v1/settings-security/consents/optional_analytics/grant",
            headers=_headers(user_actor, key=grant_key),
            json={"expected_version": 2, "reason": "Mismatch"},
        )
        assert grant_idem.status_code == 409
        assert grant_idem.headers.get("cache-control") == "no-store"

        enf_ok = await client.get(
            "/api/v1/settings-security/consents/optional_ai_processing/enforcement",
            headers=_headers(user_actor),
        )
        assert enf_ok.status_code == 200
        assert enf_ok.headers.get("cache-control") == "no-store"

        lookup_ok = await client.get(
            f"/api/v1/settings-security/requests/{corr_id}",
            headers=_headers(user_actor),
        )
        assert lookup_ok.status_code == 200
        assert lookup_ok.headers.get("cache-control") == "no-store"

        for bad_method, bad_path, bad_body in (
            (
                "POST",
                "/api/v1/settings-security/requests",
                {"purpose": "unknown_purpose", "expected_version": 1},
            ),
            (
                "POST",
                "/api/v1/settings/consent/revoke",
                {"purpose": "optional_analytics", "expected_version": 1},
            ),
            (
                "POST",
                "/api/v1/settings/consent/revoke",
                {"purpose": "unknown_ai_purpose", "expected_version": 1},
            ),
            (
                "POST",
                "/api/v1/settings-security/consents/unknown_purpose/grant",
                {"expected_version": 1},
            ),
            (
                "GET",
                "/api/v1/settings-security/consents/unknown_purpose/enforcement",
                None,
            ),
            (
                "GET",
                "/api/v1/settings-security/requests/%20%20%20",
                None,
            ),
        ):
            if bad_method == "GET":
                bad_res = await client.get(bad_path, headers=_headers(user_actor))
            else:
                bad_res = await client.post(
                    bad_path,
                    headers=_headers(user_actor, key=str(uuid.uuid4())),
                    json=bad_body,
                )
            assert bad_res.status_code == 422, f"{bad_method} {bad_path}: {bad_res.text}"
            assert bad_res.headers.get("cache-control") == "no-store"

        for forbidden_actor in (platform_admin, multi_owner, former_staff):
            for method, path, body in (
                ("GET", "/api/v1/settings-security/consents", None),
                (
                    "POST",
                    "/api/v1/settings-security/requests",
                    {"purpose": "optional_analytics", "expected_version": 1},
                ),
                (
                    "POST",
                    "/api/v1/settings/consent/revoke",
                    {"purpose": "optional_ai_processing", "expected_version": 1},
                ),
                (
                    "POST",
                    "/api/v1/settings-security/consents/optional_analytics/grant",
                    {"expected_version": 1},
                ),
                (
                    "GET",
                    "/api/v1/settings-security/consents/optional_analytics/enforcement",
                    None,
                ),
                (
                    "GET",
                    f"/api/v1/settings-security/requests/{corr_id}",
                    None,
                ),
            ):
                if method == "GET":
                    res = await client.get(path, headers=_headers(forbidden_actor))
                else:
                    res = await client.post(
                        path,
                        headers=_headers(forbidden_actor, key=str(uuid.uuid4())),
                        json=body,
                    )
                expected_status = 401 if forbidden_actor is platform_admin else 403
                assert res.status_code == expected_status, f"{method} {path}: {res.text}"
                assert res.headers.get("cache-control") == "no-store"


async def test_set_tenant_context_is_transaction_scoped_and_clears_after_commit(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env, name="Pooled Context Tenant")
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    schema = consent_env.scalar("SELECT current_schema()")
    pooled_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": str(schema)}},
    )
    pooled_factory = async_sessionmaker(pooled_engine, class_=AsyncSession, expire_on_commit=False)
    observed: list[tuple[str | None, uuid.UUID]] = []

    class SpyOwnershipRepository(BusinessOwnershipRepository):
        async def set_tenant_context(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
            await super().set_tenant_context(session, tenant_id)
            current = await session.scalar(sa.text("SELECT current_setting('app.tenant_id', true)"))
            observed.append((str(current) if current is not None else None, tenant_id))

    service = SettingsSecurityService(
        session_factory=pooled_factory,
        ownership_repo=SpyOwnershipRepository(),
    )

    async def assert_context_cleared() -> None:
        async with pooled_factory() as check_session, check_session.begin():
            leaked = await check_session.scalar(
                sa.text("SELECT current_setting('app.tenant_id', true)")
            )
            assert leaked in {None, ""}

    try:
        observed.clear()
        await service.get_overview(identity=owner.identity)
        assert observed == [(str(tenant.id), tenant.id)]
        await assert_context_cleared()

        observed.clear()
        await service.check_enforcement(
            identity=owner.identity, purpose_raw="optional_ai_processing"
        )
        assert observed == [(str(tenant.id), tenant.id)]
        await assert_context_cleared()

        observed.clear()
        await service.lookup_request(identity=owner.identity, request_id="missing-ctx-check-1")
        assert observed == [(str(tenant.id), tenant.id)]
        await assert_context_cleared()

        observed.clear()
        await service.revoke_optional_consent(
            identity=owner.identity,
            body=RevokeConsentRequest(purpose="optional_analytics", expected_version=1),
            idempotency_key=str(uuid.uuid4()),
            correlation_id=f"corr-ctx-{uuid.uuid4().hex[:12]}",
        )
        assert len(observed) == 2
        assert all(seen == str(tid) and tid == tenant.id for seen, tid in observed)
        await assert_context_cleared()

        observed.clear()
        await service.revoke_ai_consent(
            identity=owner.identity,
            body=RevokeAiConsentRequest(purpose="optional_ai_processing", expected_version=1),
            idempotency_key=str(uuid.uuid4()),
            correlation_id=f"corr-ctx-{uuid.uuid4().hex[:12]}",
        )
        assert len(observed) == 2
        assert all(seen == str(tid) and tid == tenant.id for seen, tid in observed)
        await assert_context_cleared()

        observed.clear()
        await service.grant_consent(
            identity=owner.identity,
            purpose_raw="optional_analytics",
            body=GrantConsentRequest(expected_version=2),
            idempotency_key=str(uuid.uuid4()),
            correlation_id=f"corr-ctx-{uuid.uuid4().hex[:12]}",
        )
        assert len(observed) == 2
        assert all(seen == str(tid) and tid == tenant.id for seen, tid in observed)
        await assert_context_cleared()
    finally:
        await pooled_engine.dispose()


async def test_two_parallel_revoke_requests_same_version_persist_one_record_and_audit(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env, name="Parallel Pair Tenant")
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")

    async def attempt() -> tuple[int, str | None]:
        async with AsyncClient(
            transport=ASGITransport(app=consent_env.app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/settings-security/requests",
                json={
                    "purpose": "optional_analytics",
                    "expected_version": 1,
                    "policy_version": "2026-01",
                },
                headers=_headers(owner, key=str(uuid.uuid4()), request_id=str(uuid.uuid4())),
            )
            return resp.status_code, resp.headers.get("cache-control")

    results = await asyncio.gather(attempt(), attempt())
    statuses = [status for status, _ in results]
    assert sorted(statuses) == [200, 409]
    assert all(cache == "no-store" for _, cache in results)
    assert _counts(consent_env, tenant.id) == {
        "states": 1,
        "records": 1,
        "idempotency": 1,
        "audits": 1,
    }


async def test_mutate_consent_commits_quarantine_conflict_row_on_forbidden(
    consent_env: ConsentEnv,
) -> None:
    tenant_a = await _create_tenant(consent_env, name="Conflict A")
    tenant_b = await _create_tenant(consent_env, name="Conflict B")
    owner = await _create_actor(consent_env, tenant_id=tenant_a.id, db_role="owner")
    async with consent_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=tenant_b.id,
                user_id=owner.identity.user_id,
                role="owner",
                status="active",
            )
        )

    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        unauth = await client.get("/api/v1/settings-security/consents")
        assert unauth.status_code == 401
        assert unauth.headers.get("cache-control") == "no-store"

        bad_limit = await client.get(
            "/api/v1/settings-security/consents?limit=-1",
            headers=_headers(owner, request_id="req-bad-limit-1234"),
        )
        assert bad_limit.status_code == 422
        assert bad_limit.headers.get("cache-control") == "no-store"
        assert bad_limit.headers.get("x-request-id") == "req-bad-limit-1234"
        assert bad_limit.json()["request_id"] == "req-bad-limit-1234"

        resp = await client.post(
            "/api/v1/settings-security/requests",
            json={
                "purpose": "optional_analytics",
                "expected_version": 1,
                "policy_version": "2026-01",
            },
            headers=_headers(owner, key=str(uuid.uuid4()), request_id="req-quarantine-1234"),
        )
        assert resp.status_code == 403
        assert resp.headers.get("cache-control") == "no-store"
        assert resp.headers.get("x-request-id") == "req-quarantine-1234"
        assert resp.json()["request_id"] == "req-quarantine-1234"

    conflicts = consent_env.scalar(
        "SELECT COUNT(*) FROM business_ownership_conflicts "
        "WHERE user_id = :uid AND status = 'quarantined'",
        uid=str(owner.identity.user_id),
    )
    assert int(conflicts or 0) == 1


async def test_set_tenant_context_clears_on_rollback_and_matches_backend_pid(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env, name="Rollback Ctx Tenant")
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    schema = consent_env.scalar("SELECT current_schema()")
    pooled_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": str(schema)}},
    )
    pooled_factory = async_sessionmaker(pooled_engine, class_=AsyncSession, expire_on_commit=False)
    observed_pids: list[tuple[str, int]] = []

    class FailingSpyOwnership(BusinessOwnershipRepository):
        async def set_tenant_context(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
            await super().set_tenant_context(session, tenant_id)
            current = await session.scalar(sa.text("SELECT current_setting('app.tenant_id', true)"))
            pid = int((await session.scalar(sa.text("SELECT pg_backend_pid()"))) or 0)
            observed_pids.append((str(current or ""), pid))
            raise ForbiddenError("forced rollback")

    service = SettingsSecurityService(
        session_factory=pooled_factory,
        ownership_repo=FailingSpyOwnership(),
    )
    try:
        with pytest.raises(ForbiddenError):
            await service.get_overview(identity=owner.identity)
        assert observed_pids[0][0] == str(tenant.id)
        async with pooled_factory() as check_session, check_session.begin():
            leaked = await check_session.scalar(
                sa.text("SELECT current_setting('app.tenant_id', true)")
            )
            pid_after = int((await check_session.scalar(sa.text("SELECT pg_backend_pid()"))) or 0)
        assert leaked in {None, ""}
        assert pid_after == observed_pids[0][1]
    finally:
        await pooled_engine.dispose()


async def test_x_request_id_header_matches_body_on_200_success(
    consent_env: ConsentEnv,
) -> None:
    tenant = await _create_tenant(consent_env, name="Header Match Tenant")
    owner = await _create_actor(consent_env, tenant_id=tenant.id, db_role="owner")
    corr = "req-header-match-987654"
    async with AsyncClient(
        transport=ASGITransport(app=consent_env.app), base_url="http://test"
    ) as client:
        resp = await client.get(
            "/api/v1/settings-security/consents",
            headers=_headers(owner, request_id=corr),
        )
        assert resp.status_code == 200
        assert resp.headers.get("cache-control") == "no-store"
        assert resp.headers.get("x-request-id") == corr
        assert resp.json()["request_id"] == corr
