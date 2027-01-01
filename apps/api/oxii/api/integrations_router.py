from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.integrations.commands import (
    ConnectIntegration,
    DisconnectIntegration,
    DisconnectIntegrationInput,
)
from oxii.modules.integrations.queries import (
    get_connection,
    list_connections,
    list_providers,
    lookup_request,
)
from oxii.modules.workspace.operations import open_context

router = APIRouter(
    tags=["integrations"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)

Factory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]


@router.get("/integrations/providers")
async def providers(
    request: Request,
    actor: CurrentIdentity,
) -> Response:
    items = list_providers()
    return Response(
        data={"items": items, "total": len(items)},
        request_id=get_request_id(request.scope),
    )


@router.get("/integrations")
async def connections(
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        items = await list_connections(ctx)
    return Response(
        data={"items": items, "total": len(items)},
        request_id=get_request_id(request.scope),
    )


@router.get("/integrations/requests/{request_id}")
async def request_lookup(
    request_id: str,
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await lookup_request(ctx, request_id)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.get("/integrations/{integration_id}")
async def connection_detail(
    integration_id: UUID,
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await get_connection(ctx, integration_id)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.post("/integrations/requests")
async def connect(body: ConnectIntegration, op: OperationDep) -> Response:
    body.correlation_id = op.request_id
    return await op.run(body)


@router.post("/integrations/{integration_id}/disconnect")
async def disconnect(
    integration_id: UUID,
    body: DisconnectIntegrationInput,
    op: OperationDep,
) -> Response:
    command = DisconnectIntegration.model_validate(
        {
            **body.model_dump(),
            "integration_id": integration_id,
            "correlation_id": op.request_id,
        }
    )
    return await op.run(command)
