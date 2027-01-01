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
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.notification_governance.domain import (
    NOTIFICATION_READ_EVENT,
    PREFERENCES_UPDATED_EVENT,
)
from oxii.modules.notification_governance.models import Notification
from oxii.modules.notification_governance.service import NotificationsService
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_fg35_"


@dataclass
class Actor:
    identity: Identity
    token: str


@dataclass
class NotificationEnv:
    app: Any
    engine: sa.Engine
    admin_engine: sa.Engine
    schema: str
    session_factory: async_sessionmaker[AsyncSession]
    service: NotificationsService

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()


@pytest.fixture
def ntf_env() -> Iterator[NotificationEnv]:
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
    service = NotificationsService(session_factory=session_factory)
    try:
        yield NotificationEnv(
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


async def _create_tenant(env: NotificationEnv, name: str = "Bisnis NTF") -> Tenant:
    async with env.session_factory() as session, session.begin():
        tenant = Tenant(name=name, slug=f"ntf-{uuid.uuid4().hex[:12]}")
        session.add(tenant)
        await session.flush()
        return tenant


async def _create_actor(
    env: NotificationEnv,
    tenant_id: uuid.UUID,
    *,
    role: str = "owner",
    user_status: str = "active",
    membership_role: str | None = None,
    with_membership: bool = True,
) -> Actor:
    settings = get_settings()
    async with env.session_factory() as session, session.begin():
        user = User(
            tenant_id=tenant_id,
            email=f"ntf-{uuid.uuid4().hex[:10]}@oxii.test",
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


async def _seed_notification(
    env: NotificationEnv,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    category: str = "approval_requests",
    title: str = "Usulan membutuhkan persetujuan",
    body: str = "Tinjau batas pengeluaran terbaru.",
    action_url: str | None = "/automation-policy",
) -> Notification:
    ownership = BusinessOwnershipRepository()
    async with env.session_factory() as session, session.begin():
        await ownership.set_tenant_context(session, tenant_id)
        item = Notification(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            category=category,
            channel="in_app",
            priority="high",
            title=title,
            body=body,
            action_url=action_url,
            status="unread",
            read_at=None,
            version=1,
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
async def test_mark_read_filters_pagination_and_version_conflict(
    ntf_env: NotificationEnv,
) -> None:
    tenant = await _create_tenant(ntf_env)
    actor = await _create_actor(ntf_env, tenant.id)
    n1 = await _seed_notification(
        ntf_env, tenant_id=tenant.id, user_id=actor.identity.user_id, category="approval_requests"
    )
    await _seed_notification(
        ntf_env,
        tenant_id=tenant.id,
        user_id=actor.identity.user_id,
        category="security_alerts",
        action_url="/\t/evil.example",
    )

    transport = ASGITransport(app=ntf_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        listed = await client.get("/api/v1/notifications?limit=1&offset=0", headers=_headers(actor))
        assert listed.status_code == 200
        assert listed.headers["cache-control"] == "no-store"
        data = listed.json()["data"]
        assert data["total"] == 2
        assert data["unread_count"] == 2
        assert len(data["items"]) == 1

        filtered = await client.get(
            "/api/v1/notifications?status=unread&category=security_alerts",
            headers=_headers(actor),
        )
        assert filtered.status_code == 200
        sec_items = filtered.json()["data"]["items"]
        assert len(sec_items) == 1
        assert sec_items[0]["action_url"] is None

        idem_key = str(uuid.uuid4())
        req_id = f"req-ntf-{uuid.uuid4().hex[:12]}"
        first = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor, idempotency_key=idem_key, request_id=req_id),
            json={"notification_id": str(n1.id), "expected_version": 1},
        )
        assert first.status_code == 200
        assert first.headers["cache-control"] == "no-store"
        assert first.headers["x-request-id"] == req_id
        first_data = first.json()["data"]
        assert first_data["status"] == "read"
        assert first_data["changed"] is True
        assert first_data["unread_count"] == 1
        assert first_data["event_name"] == NOTIFICATION_READ_EVENT

        replay = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor, idempotency_key=idem_key, request_id="req-ntf-retry-01"),
            json={"notification_id": str(n1.id), "expected_version": 1},
        )
        assert replay.status_code == 200
        assert replay.json()["data"]["replayed"] is True
        assert replay.json()["data"]["unread_count"] == 1

        stale_already_read = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(n1.id), "expected_version": 1},
        )
        assert stale_already_read.status_code == 409

        current_already_read = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(n1.id), "expected_version": 2},
        )
        assert current_already_read.status_code == 200
        assert current_already_read.json()["data"]["changed"] is False
        assert current_already_read.json()["data"]["unread_count"] == 1

        conflict = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor, idempotency_key=idem_key),
            json={"notification_id": str(n1.id), "expected_version": 2},
        )
        assert conflict.status_code == 409

        lookup = await client.get(
            f"/api/v1/notifications/requests/{req_id}",
            headers=_headers(actor),
        )
        assert lookup.status_code == 200
        assert lookup.json()["data"]["found"] is True

    assert (
        ntf_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = :action",
            action=NOTIFICATION_READ_EVENT,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_other_account_cross_tenant_and_suspended_with_membership_denied(
    ntf_env: NotificationEnv,
) -> None:
    tenant_a = await _create_tenant(ntf_env, "Bisnis A")
    tenant_b = await _create_tenant(ntf_env, "Bisnis B")
    owner_a = await _create_actor(ntf_env, tenant_a.id, role="owner")
    owner_b = await _create_actor(ntf_env, tenant_b.id, role="owner")
    suspended_owner = await _create_actor(
        ntf_env, tenant_a.id, role="owner", user_status="suspended", with_membership=True
    )
    other_user_a = await _create_actor(
        ntf_env, tenant_a.id, role="member", membership_role="member"
    )
    tenant_c = await _create_tenant(ntf_env, "Bisnis C")
    tenant_d = await _create_tenant(ntf_env, "Bisnis D")
    conflict_owner = await _create_actor(ntf_env, tenant_c.id, role="owner", with_membership=True)
    async with ntf_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=tenant_d.id,
                user_id=conflict_owner.identity.user_id,
                role="owner",
                status="active",
            )
        )
    notif_b = await _seed_notification(
        ntf_env, tenant_id=tenant_b.id, user_id=owner_b.identity.user_id
    )
    notif_other = await _seed_notification(
        ntf_env, tenant_id=tenant_a.id, user_id=other_user_a.identity.user_id
    )

    transport = ASGITransport(app=ntf_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        unauth = await client.get("/api/v1/notifications")
        assert unauth.status_code == 401
        assert unauth.headers["cache-control"] == "no-store"

        susp = await client.get("/api/v1/notifications", headers=_headers(suspended_owner))
        assert susp.status_code in {401, 403}

        cross_tenant = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_b.id), "expected_version": 1},
        )
        assert cross_tenant.status_code == 403
        assert cross_tenant.headers["cache-control"] == "no-store"

        same_tenant_other = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_other.id), "expected_version": 1},
        )
        assert same_tenant_other.status_code == 403

        staff_post = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(other_user_a, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_other.id), "expected_version": 1},
        )
        assert staff_post.status_code == 403

        conflict_post = await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(conflict_owner, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_other.id), "expected_version": 1},
        )
        assert conflict_post.status_code == 403
        quarantine_rows = ntf_env.scalar(
            "SELECT count(*) FROM business_ownership_conflicts "
            "WHERE user_id = :uid AND status = 'quarantined'",
            uid=conflict_owner.identity.user_id,
        )
        assert quarantine_rows == 1

    assert (
        ntf_env.scalar("SELECT status FROM notifications WHERE id = :id", id=notif_b.id) == "unread"
    )
    assert (
        ntf_env.scalar("SELECT status FROM notifications WHERE id = :id", id=notif_other.id)
        == "unread"
    )


@pytest.mark.asyncio
async def test_preferences_atomic_idempotent_and_concurrent_race(
    ntf_env: NotificationEnv,
) -> None:
    tenant_a = await _create_tenant(ntf_env, "Prefs A")
    tenant_b = await _create_tenant(ntf_env, "Prefs B")
    owner_a = await _create_actor(ntf_env, tenant_a.id)
    owner_b = await _create_actor(ntf_env, tenant_b.id)

    transport = ASGITransport(app=ntf_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        bad_cat = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "preferences": [
                    {"category": "approval_requests", "channel": "in_app", "enabled": False},
                    {"category": "unknown_cat", "channel": "in_app", "enabled": False},
                ]
            },
        )
        assert bad_cat.status_code == 422
        assert bad_cat.headers["cache-control"] == "no-store"

        bad_channel = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "preferences": [
                    {"category": "approval_requests", "channel": "sms", "enabled": True}
                ]
            },
        )
        assert bad_channel.status_code == 422
        assert ntf_env.scalar("SELECT count(*) FROM notification_preferences") == 0

        r1, r2 = await asyncio.gather(
            client.post(
                "/api/v1/notifications/preferences",
                headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
                json={
                    "preferences": [
                        {"category": "approval_requests", "channel": "email", "enabled": False}
                    ],
                    "expected_version": 1,
                },
            ),
            client.post(
                "/api/v1/notifications/preferences",
                headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
                json={
                    "preferences": [
                        {"category": "system_updates", "channel": "in_app", "enabled": False}
                    ],
                    "expected_version": 1,
                },
            ),
        )
        assert sorted([r1.status_code, r2.status_code]) == [200, 409]

        missing_ver = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=str(uuid.uuid4())),
            json={
                "preferences": [
                    {"category": "security_alerts", "channel": "email", "enabled": False}
                ]
            },
        )
        assert missing_ver.status_code == 409

        idem_key = str(uuid.uuid4())
        update_body = {
            "preferences": [{"category": "security_alerts", "channel": "email", "enabled": False}],
            "expected_version": 2,
        }
        upd = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=idem_key),
            json=update_body,
        )
        assert upd.status_code == 200
        assert upd.json()["data"]["event_name"] == PREFERENCES_UPDATED_EVENT
        replay = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=idem_key),
            json=update_body,
        )
        assert replay.status_code == 200
        assert replay.json()["data"]["replayed"] is True

        conflict = await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(owner_a, idempotency_key=idem_key),
            json={
                "preferences": [
                    {"category": "security_alerts", "channel": "email", "enabled": True}
                ],
                "expected_version": 2,
            },
        )
        assert conflict.status_code == 409

        prefs_b = await client.get("/api/v1/notifications/preferences", headers=_headers(owner_b))
        assert prefs_b.status_code == 200
        map_b = {
            (row["category"], row["channel"]): row["enabled"]
            for row in prefs_b.json()["data"]["items"]
        }
        assert map_b[("security_alerts", "email")] is True


@pytest.mark.asyncio
async def test_concurrent_mark_read_handles_race_safely(ntf_env: NotificationEnv) -> None:
    tenant = await _create_tenant(ntf_env)
    actor = await _create_actor(ntf_env, tenant.id)
    notif = await _seed_notification(ntf_env, tenant_id=tenant.id, user_id=actor.identity.user_id)

    transport = ASGITransport(app=ntf_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r1, r2 = await asyncio.gather(
            client.post(
                "/api/v1/notifications/requests",
                headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
                json={"notification_id": str(notif.id), "expected_version": 1},
            ),
            client.post(
                "/api/v1/notifications/requests",
                headers=_headers(actor, idempotency_key=str(uuid.uuid4())),
                json={"notification_id": str(notif.id), "expected_version": 1},
            ),
        )
        assert sorted([r1.status_code, r2.status_code]) == [200, 409]
    assert (
        ntf_env.scalar(
            "SELECT count(*) FROM notifications WHERE tenant_id = :tid AND read_at IS NULL",
            tid=tenant.id,
        )
        == 0
    )


@pytest.mark.asyncio
async def test_rls_enforces_crud_and_with_check_for_restricted_role(
    ntf_env: NotificationEnv,
) -> None:
    tenant_a = await _create_tenant(ntf_env, "RLS A")
    tenant_b = await _create_tenant(ntf_env, "RLS B")
    actor_a = await _create_actor(ntf_env, tenant_a.id)
    actor_b = await _create_actor(ntf_env, tenant_b.id)
    notif_a = await _seed_notification(
        ntf_env, tenant_id=tenant_a.id, user_id=actor_a.identity.user_id
    )
    notif_b = await _seed_notification(
        ntf_env, tenant_id=tenant_b.id, user_id=actor_b.identity.user_id
    )

    transport = ASGITransport(app=ntf_env.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor_a, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_a.id), "expected_version": 1},
        )
        await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(actor_a, idempotency_key=str(uuid.uuid4())),
            json={
                "preferences": [
                    {"category": "approval_requests", "channel": "in_app", "enabled": True}
                ]
            },
        )
        await client.post(
            "/api/v1/notifications/requests",
            headers=_headers(actor_b, idempotency_key=str(uuid.uuid4())),
            json={"notification_id": str(notif_b.id), "expected_version": 1},
        )
        await client.post(
            "/api/v1/notifications/preferences",
            headers=_headers(actor_b, idempotency_key=str(uuid.uuid4())),
            json={
                "preferences": [
                    {"category": "approval_requests", "channel": "in_app", "enabled": False}
                ]
            },
        )

    role_name = f"oxii_ntf_rls_{uuid.uuid4().hex[:8]}"
    with ntf_env.admin_engine.begin() as conn:
        conn.execute(sa.text(f'CREATE ROLE "{role_name}" NOLOGIN NOBYPASSRLS'))
        conn.execute(sa.text(f'GRANT USAGE ON SCHEMA "{ntf_env.schema}" TO "{role_name}"'))
        conn.execute(
            sa.text(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "
                f'"{ntf_env.schema}" TO "{role_name}"'
            )
        )
    try:
        with ntf_env.engine.connect() as conn:
            conn.execute(sa.text(f'SET LOCAL ROLE "{role_name}"'))
            assert conn.execute(sa.text("SELECT count(*) FROM notifications")).scalar() == 0
            assert (
                conn.execute(sa.text("SELECT count(*) FROM notification_preferences")).scalar() == 0
            )
            assert (
                conn.execute(
                    sa.text("SELECT count(*) FROM notification_idempotency_records")
                ).scalar()
                == 0
            )
            conn.execute(
                sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                {"tid": str(tenant_a.id)},
            )
            assert conn.execute(sa.text("SELECT count(*) FROM notifications")).scalar() == 1
            assert (
                conn.execute(sa.text("SELECT count(*) FROM notification_preferences")).scalar() == 1
            )
            assert (
                conn.execute(
                    sa.text("SELECT count(*) FROM notification_idempotency_records")
                ).scalar()
                == 2
            )
            upd = conn.execute(
                sa.text("UPDATE notifications SET title = 'hacked' WHERE id = :id"),
                {"id": notif_b.id},
            )
            assert upd.rowcount == 0
            dele = conn.execute(
                sa.text("DELETE FROM notification_preferences WHERE tenant_id = :tid"),
                {"tid": tenant_b.id},
            )
            assert dele.rowcount == 0
            with pytest.raises(ProgrammingError):
                conn.execute(
                    sa.text(
                        "INSERT INTO notifications "
                        "(id, tenant_id, user_id, category, channel, "
                        "priority, title, body, status, version) "
                        "VALUES (:id, :tid, :uid, 'system_updates', 'in_app', "
                        "'low', 'x', 'y', 'unread', 1)"
                    ),
                    {"id": uuid.uuid4(), "tid": tenant_b.id, "uid": actor_b.identity.user_id},
                )
            conn.rollback()
        with ntf_env.engine.connect() as conn:
            forced = conn.execute(
                sa.text(
                    "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = :schema AND c.relname IN "
                    "('notifications', 'notification_preferences', "
                    "'notification_idempotency_records') "
                    "AND c.relforcerowsecurity"
                ),
                {"schema": ntf_env.schema},
            ).scalar()
            assert forced == 3
    finally:
        with ntf_env.admin_engine.begin() as conn:
            conn.execute(
                sa.text(
                    "REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "
                    f'"{ntf_env.schema}" FROM "{role_name}"'
                )
            )
            conn.execute(sa.text(f'REVOKE USAGE ON SCHEMA "{ntf_env.schema}" FROM "{role_name}"'))
            conn.execute(sa.text(f'DROP ROLE IF EXISTS "{role_name}"'))


@pytest.mark.asyncio
async def test_set_tenant_context_clears_on_pooled_commit_and_rollback(
    ntf_env: NotificationEnv,
) -> None:
    tenant = await _create_tenant(ntf_env)
    ownership = BusinessOwnershipRepository()
    pooled = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_size=1,
        max_overflow=0,
        connect_args={"server_settings": {"search_path": ntf_env.schema}},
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
