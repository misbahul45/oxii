from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import select

from oxii.core.errors import AppError, ErrorCode, ForbiddenError
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.integrations.domain import (
    CONNECTED_EVENT,
    CONNECTION_KIND,
    DISCONNECTED_EVENT,
    PENDING_REASON_WRITE_SCOPE,
    REQUEST_KIND,
    STATE_CONNECTED,
    STATE_DISCONNECTED,
    STATE_PENDING,
    SYNC_IDLE,
    SYNC_KIND,
    SYNC_RUNNING,
    SYNC_STOPPED,
    assert_read_only_request,
    connection_uuid,
    normalize_scopes,
    provider_demands_write,
    public_connection,
    resolve_provider,
    secret_reference,
)
from oxii.modules.settings_security.domain import DEFAULT_POLICY_VERSION, ConsentDecision
from oxii.modules.settings_security.models import ConsentState
from oxii.modules.workspace.operations import (
    BusinessCommand,
    Context,
    Data,
    WorkspaceInput,
)


def _parse_timestamp(raw: str) -> datetime | None:
    try:
        return datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


async def _consent_snapshot(ctx: Context, purpose: str) -> dict[str, Any]:
    state = await ctx.db.scalar(
        select(ConsentState).where(
            ConsentState.tenant_id == ctx.actor.tenant_id,
            ConsentState.purpose == purpose,
        )
    )
    if state is None:
        return {
            "purpose": purpose,
            "decision": ConsentDecision.GRANTED.value,
            "consent_id": None,
            "policy_version": DEFAULT_POLICY_VERSION,
            "version": 1,
            "withdrawn_at": None,
        }
    if state.decision != ConsentDecision.GRANTED.value:
        raise ForbiddenError(
            f"Consent for {purpose} is revoked; grant it in settings before connecting"
        )
    return {
        "purpose": state.purpose,
        "decision": state.decision,
        "consent_id": str(state.last_record_id) if state.last_record_id else None,
        "policy_version": state.policy_version,
        "version": state.version,
        "withdrawn_at": state.withdrawn_at.isoformat() if state.withdrawn_at else None,
    }


class ConnectIntegrationInput(WorkspaceInput):
    provider: str = Field(min_length=1, max_length=64)
    external_account_ref: str = Field(min_length=1, max_length=200)
    scopes: list[str] = Field(default_factory=list, max_length=16)
    expected_version: int | None = Field(default=None, ge=1)
    correlation_id: str | None = Field(default=None, max_length=128, exclude=True)


class ConnectIntegration(ConnectIntegrationInput, BusinessCommand):
    legacy_role = "owner"

    async def apply(self, ctx: Context) -> Data:
        spec = resolve_provider(self.provider)
        requested = normalize_scopes(self.scopes) or list(spec.read_scopes)
        assert_read_only_request(spec, requested)
        consent = await _consent_snapshot(ctx, spec.consent_purpose.value)
        connection_id = connection_uuid(
            ctx.actor.tenant_id, spec.provider, self.external_account_ref
        )
        existing = await ctx.lookup(CONNECTION_KIND, connection_id)
        if (
            existing is not None
            and self.expected_version is not None
            and self.expected_version != existing.get("version", 1)
        ):
            raise AppError(
                ErrorCode.VERSION_CONFLICT,
                "Integration connection was updated by another request; reload and retry",
                409,
            )
        base_version = existing.get("version", 0) if existing else 0

        request_detail = {
            "request_id": self.correlation_id,
            "integration_id": str(connection_id),
            "provider": spec.provider,
        }

        demanded_write = provider_demands_write(spec)
        if demanded_write:
            payload: Data = {
                "connection_id": str(connection_id),
                "provider": spec.provider,
                "external_account_ref": self.external_account_ref,
                "state": STATE_PENDING,
                "scopes": requested,
                "requested_scopes": list(spec.requested_scopes),
                "pending_reason": PENDING_REASON_WRITE_SCOPE,
                "pending_detail": demanded_write,
                "consent": consent,
                "secret_ref": None,
                "connected_by": None,
                "connected_at": None,
                "disconnected_at": None,
                "credential_revoked_at": None,
                "version": base_version + 1,
            }
            await ctx.put(CONNECTION_KIND, connection_id, payload)
            await ctx.put(
                REQUEST_KIND,
                uuid4(),
                {**request_detail, "status": STATE_PENDING, "reason": PENDING_REASON_WRITE_SCOPE},
            )
            return {
                "status": STATE_PENDING,
                "reason": PENDING_REASON_WRITE_SCOPE,
                "detail": demanded_write,
                "integration_id": str(connection_id),
                "provider": spec.provider,
                "request_id": self.correlation_id,
                "version": payload["version"],
            }

        if existing is not None and existing.get("state") == STATE_CONNECTED:
            await ctx.put(
                REQUEST_KIND,
                uuid4(),
                {**request_detail, "status": STATE_CONNECTED, "replayed": True},
            )
            result = public_connection(existing)
            result["status"] = STATE_CONNECTED
            result["request_id"] = self.correlation_id
            return result

        version = base_version + 1
        now_iso = ctx.now.isoformat()
        payload = {
            "connection_id": str(connection_id),
            "provider": spec.provider,
            "external_account_ref": self.external_account_ref,
            "state": STATE_CONNECTED,
            "scopes": requested,
            "requested_scopes": list(spec.requested_scopes),
            "pending_reason": None,
            "consent": consent,
            "secret_ref": secret_reference(ctx.actor.tenant_id, connection_id),
            "credential_revoked_at": None,
            "connected_by": str(ctx.actor.user_id),
            "connected_at": now_iso,
            "disconnected_at": None,
            "version": version,
        }
        await ctx.put(CONNECTION_KIND, connection_id, payload)
        await ctx.put(
            SYNC_KIND,
            connection_id,
            {
                "connection_id": str(connection_id),
                "status": SYNC_IDLE,
                "locked_until": None,
                "stopped_at": None,
                "updated_at": now_iso,
            },
        )
        await ctx.put(
            REQUEST_KIND, uuid4(), {**request_detail, "status": STATE_CONNECTED, "version": version}
        )
        await create_audit_log(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            user_id=ctx.actor.user_id,
            action=CONNECTED_EVENT,
            resource_type=CONNECTION_KIND,
            resource_id=str(connection_id),
            details={
                "event": CONNECTED_EVENT,
                "version": version,
                "correlation_id": self.correlation_id or str(connection_id),
            },
        )
        await ctx.db.flush()
        result = public_connection(payload)
        result["status"] = STATE_CONNECTED
        result["request_id"] = self.correlation_id
        return result


class DisconnectIntegrationInput(WorkspaceInput):
    expected_version: int = Field(ge=1)
    correlation_id: str | None = Field(default=None, max_length=128, exclude=True)


class DisconnectIntegration(DisconnectIntegrationInput, BusinessCommand):
    legacy_role = "owner"

    integration_id: UUID

    async def apply(self, ctx: Context) -> Data:
        connection = await ctx.get(CONNECTION_KIND, self.integration_id)
        if connection.get("state") != STATE_CONNECTED:
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Integration connection is not active",
                409,
            )
        if connection.get("version", 1) != self.expected_version:
            raise AppError(
                ErrorCode.VERSION_CONFLICT,
                "Integration connection was updated by another request; reload and retry",
                409,
            )
        sync = await ctx.lookup(SYNC_KIND, self.integration_id) or {}
        locked_until = _parse_timestamp(str(sync.get("locked_until") or ""))
        sync_running = sync.get("status") == SYNC_RUNNING
        if sync_running and locked_until is not None and locked_until > ctx.now:
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Active synchronization has not stopped safely; retry after it drains",
                409,
            )
        now_iso = ctx.now.isoformat()
        version = connection.get("version", 1) + 1
        await ctx.put(
            SYNC_KIND,
            self.integration_id,
            {
                "connection_id": str(self.integration_id),
                "status": SYNC_STOPPED,
                "locked_until": None,
                "stopped_at": now_iso,
                "updated_at": now_iso,
            },
        )
        updated = {
            **connection,
            "state": STATE_DISCONNECTED,
            "secret_ref": None,
            "credential_revoked_at": now_iso,
            "disconnected_at": now_iso,
            "version": version,
        }
        await ctx.put(CONNECTION_KIND, self.integration_id, updated)
        await create_audit_log(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            user_id=ctx.actor.user_id,
            action=DISCONNECTED_EVENT,
            resource_type=CONNECTION_KIND,
            resource_id=str(self.integration_id),
            details={
                "event": DISCONNECTED_EVENT,
                "version": version,
                "correlation_id": self.correlation_id or str(self.integration_id),
            },
        )
        await ctx.db.flush()
        return {
            "status": STATE_DISCONNECTED,
            "integration_id": str(self.integration_id),
            "provider": connection["provider"],
            "credential_revoked": True,
            "sync_status": SYNC_STOPPED,
            "version": version,
            "request_id": self.correlation_id,
        }
