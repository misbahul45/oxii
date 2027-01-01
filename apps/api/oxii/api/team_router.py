from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from oxii.api.exception_handlers import (
    app_error_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_error_handler,
)
from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError
from oxii.core.security import Identity
from oxii.modules.team.schemas import (
    TeamActivityListResponse,
    TeamInvitationDecisionResponse,
    TeamInvitationListResponse,
    TeamInvitationRevokeRequest,
    TeamInvitationTokenRequest,
    TeamInviteRequest,
    TeamInviteResponse,
    TeamMemberListResponse,
    TeamMemberRemoveRequest,
    TeamMemberRemoveResponse,
    TeamPermissionsResponse,
    TeamPermissionUpdateRequest,
    TeamRoleUpdateRequest,
    TeamRoleUpdateResponse,
)
from oxii.modules.team.service import TeamService


class NoStoreRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_handler = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                response = await original_handler(request)
            except AppError as exc:
                response = await app_error_handler(request, exc)
            except RequestValidationError as exc:
                response = await validation_error_handler(request, exc)
            except StarletteHTTPException as exc:
                response = await http_exception_handler(request, exc)
            except Exception as exc:
                response = await unhandled_exception_handler(request, exc)
            response.headers["Cache-Control"] = "no-store"
            return response

        return handler


router = APIRouter(tags=["team"], route_class=NoStoreRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_team_service(session_factory: SessionFactory) -> TeamService:
    return TeamService(settings=get_settings(), session_factory=session_factory)


Service = Annotated[TeamService, Depends(get_team_service)]


@router.post(
    "/requests",
    response_model=TeamInviteResponse,
    status_code=201,
    summary="Invite a new team member",
)
async def invite_member(
    *,
    request: Request,
    body: TeamInviteRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamInviteResponse:
    data = await service.invite_member(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return TeamInviteResponse(data=data, request_id=get_request_id(request.scope))


@router.get(
    "/invitations",
    response_model=TeamInvitationListResponse,
    summary="List invitations for the active workspace",
)
async def list_invitations(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    status: Annotated[
        Literal["pending", "accepted", "rejected", "revoked", "expired"] | None,
        Query(),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TeamInvitationListResponse:
    data = await service.list_invitations(
        identity=identity, status=status, limit=limit, offset=offset
    )
    return TeamInvitationListResponse(data=data, request_id=get_request_id(request.scope))


@router.post(
    "/invitations/{invitation_id}/revoke",
    response_model=TeamInvitationDecisionResponse,
    summary="Revoke a pending team invitation",
)
async def revoke_invitation(
    *,
    request: Request,
    invitation_id: uuid.UUID,
    body: TeamInvitationRevokeRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamInvitationDecisionResponse:
    data = await service.revoke_invitation(
        identity=identity,
        invitation_id=invitation_id,
        body=body,
        idempotency_key=idempotency_key,
    )
    return TeamInvitationDecisionResponse(data=data, request_id=get_request_id(request.scope))


@router.post(
    "/invitations/accept",
    response_model=TeamInvitationDecisionResponse,
    summary="Accept a team invitation using its token",
)
async def accept_invitation(
    *,
    request: Request,
    body: TeamInvitationTokenRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamInvitationDecisionResponse:
    data = await service.accept_invitation(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return TeamInvitationDecisionResponse(data=data, request_id=get_request_id(request.scope))


@router.post(
    "/invitations/reject",
    response_model=TeamInvitationDecisionResponse,
    summary="Reject a team invitation using its token",
)
async def reject_invitation(
    *,
    request: Request,
    body: TeamInvitationTokenRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamInvitationDecisionResponse:
    data = await service.reject_invitation(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return TeamInvitationDecisionResponse(data=data, request_id=get_request_id(request.scope))


@router.get(
    "/members",
    response_model=TeamMemberListResponse,
    summary="List workspace team members with effective permissions and active job counts",
)
async def list_members(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TeamMemberListResponse:
    data = await service.list_members(identity=identity, limit=limit, offset=offset)
    return TeamMemberListResponse(data=data, request_id=get_request_id(request.scope))


@router.patch(
    "/members/{member_id}/role",
    response_model=TeamRoleUpdateResponse,
    summary="Update a workspace member role",
)
async def update_member_role(
    *,
    request: Request,
    member_id: uuid.UUID,
    body: TeamRoleUpdateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamRoleUpdateResponse:
    data = await service.update_member_role(
        identity=identity,
        member_id=member_id,
        body=body,
        idempotency_key=idempotency_key,
    )
    return TeamRoleUpdateResponse(data=data, request_id=get_request_id(request.scope))


@router.post(
    "/members/{member_id}/remove",
    response_model=TeamMemberRemoveResponse,
    summary="Remove a workspace member with atomic active job reassignment",
)
async def remove_member(
    *,
    request: Request,
    member_id: uuid.UUID,
    body: TeamMemberRemoveRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamMemberRemoveResponse:
    data = await service.remove_member(
        identity=identity,
        member_id=member_id,
        body=body,
        idempotency_key=idempotency_key,
    )
    return TeamMemberRemoveResponse(data=data, request_id=get_request_id(request.scope))


@router.get(
    "/permissions",
    response_model=TeamPermissionsResponse,
    summary="Get built-in role permissions, tenant overrides, and effective matrix",
)
async def get_permissions(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
) -> TeamPermissionsResponse:
    data = await service.get_permissions(identity=identity)
    return TeamPermissionsResponse(data=data, request_id=get_request_id(request.scope))


@router.patch(
    "/permissions",
    response_model=TeamPermissionsResponse,
    summary="Upsert a tenant role permission override",
)
async def update_permission(
    *,
    request: Request,
    body: TeamPermissionUpdateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> TeamPermissionsResponse:
    data = await service.update_permission(
        identity=identity, body=body, idempotency_key=idempotency_key
    )
    return TeamPermissionsResponse(data=data, request_id=get_request_id(request.scope))


@router.get(
    "/activity",
    response_model=TeamActivityListResponse,
    summary="List team governance audit activity",
)
async def list_activity(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TeamActivityListResponse:
    data = await service.list_activity(identity=identity, limit=limit, offset=offset)
    return TeamActivityListResponse(data=data, request_id=get_request_id(request.scope))
