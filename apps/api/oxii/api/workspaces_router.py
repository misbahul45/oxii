from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.workspaces.schemas import (
    BranchCreateRequest,
    BranchResponse,
    BranchUpdateRequest,
    OwnershipTransferRequest,
    OwnershipTransferResponse,
    WorkspaceArchiveRequest,
    WorkspaceArchiveResponse,
    WorkspaceCreateRequest,
    WorkspaceDetailResponse,
    WorkspaceListResponse,
    WorkspaceMemberListResponse,
    WorkspaceSelectRequest,
    WorkspaceSessionResponse,
    WorkspaceSwitchRequest,
    WorkspaceUpdateRequest,
)
from oxii.modules.workspaces.service import WorkspaceService

workspace_router = APIRouter(tags=["workspaces"])
workspaces_router = APIRouter(tags=["workspaces"])

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_workspace_service(session_factory: SessionFactory) -> WorkspaceService:
    return WorkspaceService(settings=get_settings(), session_factory=session_factory)


Service = Annotated[WorkspaceService, Depends(get_workspace_service)]


@workspace_router.post(
    "/requests",
    response_model=WorkspaceSessionResponse,
    summary="Select an active workspace by slug",
)
async def select_workspace(
    *,
    request: Request,
    body: WorkspaceSelectRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> WorkspaceSessionResponse:
    data = await service.select_workspace(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return WorkspaceSessionResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.get(
    "",
    response_model=WorkspaceListResponse,
    summary="List active workspaces for the current user",
)
async def list_workspaces(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> WorkspaceListResponse:
    data = await service.list_workspaces(identity=identity, limit=limit, offset=offset)
    return WorkspaceListResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.post(
    "",
    response_model=WorkspaceDetailResponse,
    status_code=201,
    summary="Create a new workspace",
)
async def create_workspace(
    *,
    request: Request,
    body: WorkspaceCreateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> WorkspaceDetailResponse:
    data = await service.create_workspace(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return WorkspaceDetailResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.get(
    "/current",
    response_model=WorkspaceDetailResponse,
    summary="Get the currently active workspace",
)
async def get_current_workspace(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
) -> WorkspaceDetailResponse:
    data = await service.get_current_workspace(identity=identity)
    return WorkspaceDetailResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.patch(
    "/current",
    response_model=WorkspaceDetailResponse,
    summary="Update identity and settings of the active workspace",
)
async def update_current_workspace(
    *,
    request: Request,
    body: WorkspaceUpdateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> WorkspaceDetailResponse:
    data = await service.update_current_workspace(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return WorkspaceDetailResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.post(
    "/current/branches",
    response_model=BranchResponse,
    status_code=201,
    summary="Create a branch in the active workspace",
)
async def create_branch(
    *,
    request: Request,
    body: BranchCreateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> BranchResponse:
    data = await service.create_branch(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return BranchResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.patch(
    "/current/branches/{branch_id}",
    response_model=BranchResponse,
    summary="Update a branch in the active workspace",
)
async def update_branch(
    *,
    request: Request,
    branch_id: uuid.UUID,
    body: BranchUpdateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> BranchResponse:
    data = await service.update_branch(
        identity=identity,
        branch_id=branch_id,
        body=body,
        idempotency_key=idempotency_key,
    )
    return BranchResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.get(
    "/current/members",
    response_model=WorkspaceMemberListResponse,
    summary="List members of the active workspace",
)
async def list_members(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> WorkspaceMemberListResponse:
    data = await service.list_members(identity=identity, limit=limit, offset=offset)
    return WorkspaceMemberListResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.post(
    "/current/ownership/transfer",
    response_model=OwnershipTransferResponse,
    summary="Transfer ownership of the active workspace",
)
async def transfer_ownership(
    *,
    request: Request,
    body: OwnershipTransferRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> OwnershipTransferResponse:
    data = await service.transfer_ownership(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return OwnershipTransferResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.post(
    "/current/archive",
    response_model=WorkspaceArchiveResponse,
    summary="Archive the active workspace and revoke all sessions",
)
async def archive_current_workspace(
    *,
    request: Request,
    body: WorkspaceArchiveRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> WorkspaceArchiveResponse:
    data = await service.archive_current_workspace(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return WorkspaceArchiveResponse(data=data, request_id=get_request_id(request.scope))


@workspaces_router.post(
    "/{workspace_id}/switch",
    response_model=WorkspaceSessionResponse,
    summary="Switch the active workspace for the current user",
)
async def switch_workspace(
    *,
    request: Request,
    workspace_id: uuid.UUID,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
    body: WorkspaceSwitchRequest = Body(default_factory=WorkspaceSwitchRequest),
) -> WorkspaceSessionResponse:
    data = await service.switch_workspace(
        identity=identity,
        workspace_id=workspace_id,
        body=body,
        idempotency_key=idempotency_key,
    )
    return WorkspaceSessionResponse(data=data, request_id=get_request_id(request.scope))
