from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import AppError, ForbiddenError
from oxii.core.security import create_session_token
from oxii.modules.audit.models import AuditLog
from oxii.modules.integrations.commands import ConnectIntegration, DisconnectIntegration
from oxii.modules.integrations.domain import (
    CONNECTED_EVENT,
    CONNECTION_KIND,
    DISCONNECTED_EVENT,
    STATE_CONNECTED,
    STATE_DISCONNECTED,
    STATE_PENDING,
    SYNC_KIND,
    SYNC_RUNNING,
    SYNC_STOPPED,
    connection_uuid,
)
from oxii.modules.settings_security.models import ConsentState
from oxii.modules.workspace.models import WorkspaceRecord
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration

CONNECT_BODY = {
    "provider": "shopee_catalog",
    "external_account_ref": "shop-1",
    "scopes": ["catalog:read"],
}


async def _audit_actions(db: AsyncSession, tenant_id) -> list[str]:
    return list(
        await db.scalars(
            select(AuditLog.action).where(
                AuditLog.tenant_id == tenant_id,
                AuditLog.action.in_([CONNECTED_EVENT, DISCONNECTED_EVENT]),
            )
        )
    )


async def test_connect_records_scope_and_consent_time() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        key = str(uuid4())
        result = await shop.run(
            "USER",
            ConnectIntegration,
            key=key,
            **{
                **CONNECT_BODY,
                "workspace_slug": shop.tenant.slug,
                "correlation_id": "req-test-0001",
            },
        )
        assert result["status"] == STATE_CONNECTED
        assert result["secret_ref"] is None
        assert result["consent"]["purpose"] == "catalog:read"
        assert result["scopes"] == ["catalog:read"]
        assert result["consent" if "consent" in result else "integration_id"]
        connection_id = result["integration_id"]
        assert connection_id == str(
            connection_uuid(shop.tenant.id, "shopee_catalog", "shop-1")
        )

        record = await db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == CONNECTION_KIND,
                WorkspaceRecord.id == connection_id,
            )
        )
        assert record["state"] == STATE_CONNECTED
        assert record["scopes"] == ["catalog:read"]
        assert record["secret_ref"].startswith("vault://integrations/")
        assert record["connected_at"]
        assert record["consent"]["purpose"] == "catalog:read"
        assert record["consent"]["decision"] == "granted"
        assert record["consent"]["policy_version"]
        assert record["version"] == 1

        actions = await _audit_actions(db, shop.tenant.id)
        assert actions == [CONNECTED_EVENT]

        replay = await shop.run(
            "USER",
            ConnectIntegration,
            key=key,
            **{
                **CONNECT_BODY,
                "workspace_slug": shop.tenant.slug,
                "correlation_id": "req-test-0002",
            },
        )
        assert replay["status"] == STATE_CONNECTED
        assert replay["integration_id"] == connection_id
        assert replay["version"] == 1
        assert await _audit_actions(db, shop.tenant.id) == [CONNECTED_EVENT]


async def test_connect_halts_pending_when_provider_demands_write() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        result = await shop.run(
            "USER",
            ConnectIntegration,
            workspace_slug=shop.tenant.slug,
            provider="marketplace_sync_pro",
            external_account_ref="pro-1",
            scopes=["catalog:read"],
        )
        assert result["status"] == STATE_PENDING
        assert result["state"] == STATE_PENDING
        assert result["secret_ref"] is None
        assert result["reason"] == "provider_requests_write_scope"
        assert "catalog:write" in result["detail"]
        record = await db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == CONNECTION_KIND,
                WorkspaceRecord.id == result["integration_id"],
            )
        )
        assert record["state"] == STATE_PENDING
        assert record["secret_ref"] is None
        assert await _audit_actions(db, shop.tenant.id) == []


async def test_connect_rejects_write_scope_request_and_unknown_provider() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConnectIntegration,
                workspace_slug=shop.tenant.slug,
                provider="shopee_catalog",
                external_account_ref="shop-1",
                scopes=["catalog:write"],
            )
        assert exc.value.status_code == 422
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConnectIntegration,
                workspace_slug=shop.tenant.slug,
                provider="fake_provider",
                external_account_ref="shop-1",
            )
        assert exc.value.status_code == 422


async def test_connect_requires_granted_consent() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        db.add(
            ConsentState(
                tenant_id=shop.tenant.id,
                purpose="optional_product_telemetry",
                policy_version="2026-01",
                decision="revoked",
                version=2,
                withdrawn_at=datetime.now(UTC),
            )
        )
        await db.flush()
        with pytest.raises(ForbiddenError):
            await shop.run(
                "USER",
                ConnectIntegration,
                workspace_slug=shop.tenant.slug,
                **CONNECT_BODY,
            )
        assert await _audit_actions(db, shop.tenant.id) == []


async def test_connect_version_conflict_returns_409() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        await shop.run(
            "USER", ConnectIntegration, workspace_slug=shop.tenant.slug, **CONNECT_BODY
        )
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConnectIntegration,
                workspace_slug=shop.tenant.slug,
                **{**CONNECT_BODY, "expected_version": 99},
            )
        assert exc.value.status_code == 409


async def test_disconnect_revokes_credential_and_stops_sync() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        connected = await shop.run(
            "USER", ConnectIntegration, workspace_slug=shop.tenant.slug, **CONNECT_BODY
        )
        integration_id = connected["integration_id"]
        key = str(uuid4())
        result = await shop.run(
            "USER",
            DisconnectIntegration,
            key=key,
            workspace_slug=shop.tenant.slug,
            integration_id=integration_id,
            expected_version=1,
        )
        assert result["status"] == STATE_DISCONNECTED
        assert result["state"] == STATE_DISCONNECTED
        assert result["secret_ref"] is None
        assert result["credential_revoked"] is True
        assert result["sync_status"] == SYNC_STOPPED
        assert result["version"] == 2

        record = await db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == CONNECTION_KIND,
                WorkspaceRecord.id == integration_id,
            )
        )
        assert record["state"] == STATE_DISCONNECTED
        assert record["secret_ref"] is None
        assert record["credential_revoked_at"]
        sync = await db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == SYNC_KIND,
                WorkspaceRecord.id == integration_id,
            )
        )
        assert sync["status"] == SYNC_STOPPED
        assert await _audit_actions(db, shop.tenant.id) == [CONNECTED_EVENT, DISCONNECTED_EVENT]

        replay = await shop.run(
            "USER",
            DisconnectIntegration,
            key=key,
            workspace_slug=shop.tenant.slug,
            integration_id=integration_id,
            expected_version=1,
        )
        assert replay["status"] == STATE_DISCONNECTED
        assert replay["version"] == 2


async def test_disconnect_rejected_while_sync_running() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        connected = await shop.run(
            "USER", ConnectIntegration, workspace_slug=shop.tenant.slug, **CONNECT_BODY
        )
        integration_id = connected["integration_id"]
        running_until = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
        await db.execute(
            WorkspaceRecord.__table__.update()
            .where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == SYNC_KIND,
                WorkspaceRecord.id == integration_id,
            )
            .values(
                payload={
                    "connection_id": integration_id,
                    "status": SYNC_RUNNING,
                    "locked_until": running_until,
                    "stopped_at": None,
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            )
        )
        await db.flush()
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                DisconnectIntegration,
                workspace_slug=shop.tenant.slug,
                integration_id=integration_id,
                expected_version=1,
            )
        assert exc.value.status_code == 409
        record = await db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == shop.tenant.id,
                WorkspaceRecord.kind == CONNECTION_KIND,
                WorkspaceRecord.id == integration_id,
            )
        )
        assert record["state"] == STATE_CONNECTED
        assert record["secret_ref"] is not None
        assert await _audit_actions(db, shop.tenant.id) == [CONNECTED_EVENT]


async def test_cross_tenant_disconnect_is_forbidden() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        connected = await shop.run(
            "USER", ConnectIntegration, workspace_slug=shop.tenant.slug, **CONNECT_BODY
        )
        other = Shop(db)
        await other.provision_user()
        with pytest.raises(ForbiddenError):
            await other.run(
                "USER",
                DisconnectIntegration,
                workspace_slug=other.tenant.slug,
                integration_id=connected["integration_id"],
                expected_version=1,
            )


async def test_integrations_http_flow() -> None:
    engine = create_engine(get_settings())
    async with AsyncSession(engine) as db:
        shop = Shop(db)
        actor = await shop.provision_user()
        slug = shop.tenant.slug
        factory = async_sessionmaker(
            await db.connection(),
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        app = create_app()
        app.dependency_overrides[get_session_factory] = lambda: factory
        token = create_session_token(
            user_id=actor.user_id,
            tenant_id=actor.tenant_id,
            email=actor.email,
            role=actor.role,
            session_id=actor.session_id,
            secret=get_settings().session_secret_value,
            ttl_seconds=300,
        )
        headers = {"Authorization": f"Bearer {token}"}

        async def call(method: str, path: str, body: dict | None = None, key: str | None = None):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                request_headers = dict(headers)
                if key:
                    request_headers["Idempotency-Key"] = key
                return await client.request(
                    method, f"/api/v1{path}", json=body, headers=request_headers
                )

        providers = await call("GET", "/integrations/providers")
        assert providers.status_code == 200, providers.text
        provider_keys = {item["provider"] for item in providers.json()["data"]["items"]}
        assert "shopee_catalog" in provider_keys

        connect_key = str(uuid4())
        connect = await call(
            "POST",
            "/integrations/requests",
            {"workspace_slug": slug, **CONNECT_BODY},
            key=connect_key,
        )
        assert connect.status_code == 200, connect.text
        connect_data = connect.json()["data"]
        assert connect_data["status"] == STATE_CONNECTED
        integration_id = connect_data["integration_id"]
        assert connect.json()["request_id"]

        retry = await call(
            "POST",
            "/integrations/requests",
            {"workspace_slug": slug, **CONNECT_BODY},
            key=connect_key,
        )
        assert retry.status_code == 200
        assert retry.json()["data"]["integration_id"] == integration_id
        assert retry.json()["data"]["version"] == 1

        conflict = await call(
            "POST",
            "/integrations/requests",
            {"workspace_slug": slug, **CONNECT_BODY, "expected_version": 42},
            key=str(uuid4()),
        )
        assert conflict.status_code == 409

        listing = await call("GET", f"/integrations?workspace_slug={slug}")
        assert listing.status_code == 200
        listed_ids = [item["integration_id"] for item in listing.json()["data"]["items"]]
        assert listed_ids == [integration_id]

        detail = await call("GET", f"/integrations/{integration_id}?workspace_slug={slug}")
        assert detail.status_code == 200
        assert detail.json()["data"]["state"] == STATE_CONNECTED

        request_id = connect.json()["request_id"]
        lookup = await call("GET", f"/integrations/requests/{request_id}?workspace_slug={slug}")
        assert lookup.status_code == 200
        assert lookup.json()["data"]["integration_id"] == integration_id

        disconnect = await call(
            "POST",
            f"/integrations/{integration_id}/disconnect",
            {"workspace_slug": slug, "expected_version": 1},
            key=str(uuid4()),
        )
        assert disconnect.status_code == 200, disconnect.text
        assert disconnect.json()["data"]["status"] == STATE_DISCONNECTED

        again = await call(
            "POST",
            f"/integrations/{integration_id}/disconnect",
            {"workspace_slug": slug, "expected_version": 2},
            key=str(uuid4()),
        )
        assert again.status_code == 409

        unauthenticated = await AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ).get("/api/v1/integrations")
        assert unauthenticated.status_code == 401
