from __future__ import annotations

from uuid import UUID

from oxii.core.errors import NotFoundError
from oxii.modules.integrations.domain import (
    CONNECTION_KIND,
    PROVIDER_CATALOG,
    REQUEST_KIND,
    public_connection,
)
from oxii.modules.workspace.operations import Context, Data


def list_providers() -> list[Data]:
    return [
        {
            "provider": spec.provider,
            "label": spec.label,
            "description": spec.description,
            "read_scopes": list(spec.read_scopes),
            "write_scopes": list(spec.write_scopes),
            "requested_scopes": list(spec.requested_scopes),
            "consent_purpose": spec.consent_purpose.value,
        }
        for spec in PROVIDER_CATALOG.values()
    ]


async def list_connections(ctx: Context) -> list[Data]:
    rows = await ctx.find(CONNECTION_KIND)
    return sorted((public_connection(row) for row in rows), key=lambda item: item["integration_id"])


async def get_connection(ctx: Context, integration_id: UUID) -> Data:
    row = await ctx.lookup(CONNECTION_KIND, integration_id)
    if row is None:
        raise NotFoundError(message="Integration connection not found")
    return public_connection(row)


async def lookup_request(ctx: Context, request_id: str) -> Data:
    cleaned = request_id.strip()
    if not cleaned or len(cleaned) > 128:
        raise NotFoundError(message="Integration request not found")
    rows = await ctx.find(REQUEST_KIND, request_id=cleaned)
    if not rows:
        raise NotFoundError(message="Integration request not found")
    return rows[0]
