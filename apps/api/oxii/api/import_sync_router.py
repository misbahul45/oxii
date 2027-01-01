from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.import_sync.commands import ConfirmImport, ConfirmImportInput, PreviewImport
from oxii.modules.import_sync.queries import get_import, list_imports
from oxii.modules.workspace.operations import open_context

router = APIRouter(
    tags=["import-sync"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)

Factory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]


@router.post("/import-sync/requests")
async def preview(body: PreviewImport, op: OperationDep) -> Response:
    body.correlation_id = op.request_id
    return await op.run(body)


@router.get("/import-sync")
async def imports(
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        items = await list_imports(ctx)
    return Response(
        data={"items": items, "total": len(items)},
        request_id=get_request_id(request.scope),
    )


@router.get("/import-sync/requests/{import_id}")
async def import_preview(
    import_id: UUID,
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await get_import(ctx, import_id)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.get("/imports/{import_id}")
async def import_detail(
    import_id: UUID,
    workspace_slug: str,
    request: Request,
    actor: CurrentIdentity,
    factory: Factory,
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await get_import(ctx, import_id)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.post("/imports/{import_id}/confirm")
async def confirm(
    import_id: UUID,
    body: ConfirmImportInput,
    op: OperationDep,
) -> Response:
    command = ConfirmImport.model_validate(
        {
            **body.model_dump(),
            "import_id": import_id,
            "correlation_id": op.request_id,
        }
    )
    return await op.run(command)
