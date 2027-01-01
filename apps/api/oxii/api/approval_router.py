from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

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
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError
from oxii.core.security import Identity
from oxii.modules.approval.schemas import (
    ApprovalListResponse,
    ApprovalLookupResponse,
    ApprovalMutationResponse,
    DecideApprovalRequest,
    RequestRevisionInput,
)
from oxii.modules.approval.service import ApprovalService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def _resolve_correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


class NoStoreApprovalRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_handler = super().get_route_handler()

        async def handler(request: Request) -> Response:
            request_id = _resolve_correlation_id(request)
            request.scope.setdefault("state", {})["request_id"] = request_id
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
            response.headers["x-request-id"] = request_id
            return response

        return handler


approval_router = APIRouter(tags=["approval"], route_class=NoStoreApprovalRoute)
approvals_router = APIRouter(tags=["approval"], route_class=NoStoreApprovalRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_approval_service(session_factory: SessionFactory) -> ApprovalService:
    return ApprovalService(session_factory=session_factory)


Service = Annotated[ApprovalService, Depends(get_approval_service)]


@approval_router.get(
    "",
    response_model=ApprovalListResponse,
    summary="List human-in-the-loop approval requests and recent decisions",
)
@approval_router.get(
    "/",
    response_model=ApprovalListResponse,
    include_in_schema=False,
)
async def list_approvals(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    status: str | None = Query(default=None, max_length=24),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApprovalListResponse:
    request_id = get_request_id(request.scope)
    data = await service.list_approvals(
        identity=identity,
        status_raw=status,
        limit=limit,
        offset=offset,
    )
    return ApprovalListResponse(data=data, request_id=request_id)


@approval_router.post(
    "/requests",
    response_model=ApprovalMutationResponse,
    summary="Confirm or reject a proposed action bound to payload hash and version",
    include_in_schema=False,
)
async def decide_approval(
    *,
    request: Request,
    body: DecideApprovalRequest,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> ApprovalMutationResponse:
    request_id = get_request_id(request.scope)
    data = await service.submit_decision(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return ApprovalMutationResponse(data=data, request_id=request_id)


@approval_router.get(
    "/requests/{request_id}",
    response_model=ApprovalLookupResponse,
    summary="Lookup approval decision status by correlation request ID",
)
async def lookup_approval_request(
    *,
    request: Request,
    request_id: str,
    identity: CurrentIdentity,
    service: Service,
) -> ApprovalLookupResponse:
    correlation_id = get_request_id(request.scope)
    data = await service.lookup_request(identity=identity, request_id=request_id)
    return ApprovalLookupResponse(data=data, request_id=correlation_id)


@approvals_router.post(
    "/{approval_id}/revision",
    response_model=ApprovalMutationResponse,
    summary="Request revision for an unsuitable approval proposal without execution",
    include_in_schema=False,
)
async def request_approval_revision(
    *,
    request: Request,
    approval_id: uuid.UUID,
    body: RequestRevisionInput,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> ApprovalMutationResponse:
    request_id = get_request_id(request.scope)
    data = await service.request_revision(
        identity=identity,
        approval_id=approval_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return ApprovalMutationResponse(data=data, request_id=request_id)
