from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from oxii.core.errors import AppError, ErrorCode
from oxii.modules.settings_security.domain import ConsentPurpose

CONNECTION_KIND = "integration_connection"
REQUEST_KIND = "integration_request"
SYNC_KIND = "integration_sync"

STATE_PENDING = "pending"
STATE_CONNECTED = "connected"
STATE_DISCONNECTED = "disconnected"

SYNC_IDLE = "idle"
SYNC_RUNNING = "running"
SYNC_STOPPED = "stopped"

CONNECTED_EVENT = "integrations.connected.v1"
DISCONNECTED_EVENT = "integration.disconnected.v1"

PENDING_REASON_WRITE_SCOPE = "provider_requests_write_scope"

SCOPE_CATALOG_READ = "catalog:read"
SCOPE_CATALOG_WRITE = "catalog:write"
SCOPE_INVENTORY_READ = "inventory:read"
SCOPE_INVENTORY_WRITE = "inventory:write"


@dataclass(frozen=True, slots=True)
class ProviderSpec:
    provider: str
    label: str
    description: str
    read_scopes: tuple[str, ...]
    write_scopes: tuple[str, ...]
    requested_scopes: tuple[str, ...]
    consent_purpose: ConsentPurpose


PROVIDER_CATALOG: dict[str, ProviderSpec] = {
    spec.provider: spec
    for spec in (
        ProviderSpec(
            provider="shopee_catalog",
            label="Shopee Catalog",
            description="Read-only catalog connection to a Shopee seller account.",
            read_scopes=(SCOPE_CATALOG_READ,),
            write_scopes=(SCOPE_CATALOG_WRITE,),
            requested_scopes=(SCOPE_CATALOG_READ,),
            consent_purpose=ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        ),
        ProviderSpec(
            provider="tokopedia_catalog",
            label="Tokopedia Catalog",
            description="Read-only catalog connection to a Tokopedia shop.",
            read_scopes=(SCOPE_CATALOG_READ,),
            write_scopes=(SCOPE_CATALOG_WRITE,),
            requested_scopes=(SCOPE_CATALOG_READ,),
            consent_purpose=ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        ),
        ProviderSpec(
            provider="pos_catalog",
            label="POS Catalog Export",
            description="Read-only catalog and stock-level export from a point-of-sale system.",
            read_scopes=(SCOPE_CATALOG_READ, SCOPE_INVENTORY_READ),
            write_scopes=(SCOPE_INVENTORY_WRITE, SCOPE_CATALOG_WRITE),
            requested_scopes=(SCOPE_CATALOG_READ, SCOPE_INVENTORY_READ),
            consent_purpose=ConsentPurpose.OPTIONAL_ANALYTICS,
        ),
        ProviderSpec(
            provider="marketplace_sync_pro",
            label="Marketplace Sync Pro",
            description=(
                "Third-party synchronizer that demands write access during its handshake; "
                "connections halt at pending until a write-capable contract exists."
            ),
            read_scopes=(SCOPE_CATALOG_READ,),
            write_scopes=(SCOPE_CATALOG_WRITE,),
            requested_scopes=(SCOPE_CATALOG_READ, SCOPE_CATALOG_WRITE),
            consent_purpose=ConsentPurpose.OPTIONAL_PRODUCT_TELEMETRY,
        ),
    )
}


def resolve_provider(raw: str) -> ProviderSpec:
    key = raw.strip().lower()
    spec = PROVIDER_CATALOG.get(key)
    if spec is None:
        raise AppError(ErrorCode.VALIDATION_ERROR, f"Unknown integration provider: {raw}", 422)
    return spec


def normalize_scopes(scopes: list[str]) -> list[str]:
    cleaned: list[str] = []
    for scope in scopes:
        value = scope.strip()
        if not value:
            raise AppError(ErrorCode.VALIDATION_ERROR, "Scope must be non-empty", 422)
        if value not in cleaned:
            cleaned.append(value)
    if len(cleaned) > 16:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Too many requested scopes", 422)
    return cleaned


def assert_read_only_request(spec: ProviderSpec, requested: list[str]) -> None:
    known = set(spec.read_scopes) | set(spec.write_scopes)
    unknown = [scope for scope in requested if scope not in known]
    if unknown:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            f"Provider {spec.provider} does not declare scopes: {', '.join(unknown)}",
            422,
        )
    write_requested = [scope for scope in requested if scope in spec.write_scopes]
    if write_requested:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Read-only catalog connections cannot request write scopes: "
            + ", ".join(write_requested),
            422,
        )


def provider_demands_write(spec: ProviderSpec) -> list[str]:
    return [scope for scope in spec.requested_scopes if scope in spec.write_scopes]


def connection_uuid(tenant_id: UUID, provider: str, external_account_ref: str) -> UUID:
    return uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"oxii:integration:{tenant_id}:{provider.strip().lower()}:{external_account_ref.strip()}",
    )


def secret_reference(tenant_id: UUID, connection_id: UUID) -> str:
    return f"vault://integrations/{tenant_id}/{connection_id}"


def public_connection(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "integration_id": payload["connection_id"],
        "provider": payload["provider"],
        "external_account_ref": payload["external_account_ref"],
        "state": payload["state"],
        "status": payload["state"],
        "scopes": payload.get("scopes", []),
        "requested_scopes": payload.get("requested_scopes", []),
        "pending_reason": payload.get("pending_reason"),
        "consent": payload.get("consent"),
        "secret_ref": payload.get("secret_ref"),
        "credential_revoked_at": payload.get("credential_revoked_at"),
        "connected_by": payload.get("connected_by"),
        "connected_at": payload.get("connected_at"),
        "disconnected_at": payload.get("disconnected_at"),
        "version": payload.get("version", 1),
    }
