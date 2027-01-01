from __future__ import annotations

import re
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
from oxii.core.errors import AppError, ForbiddenError
from oxii.core.security import Identity
from oxii.modules.support.schemas import (
    AccessRequestBody,
    AccessRequestData,
    AdminTicketDetailData,
    AdminTicketListData,
    Envelope,
    OpenSupportRequestBody,
    RedactionData,
    RedactTicketBody,
    SupportRequestData,
    SupportRequestListData,
    SupportTicketDetailData,
    TicketReplyBody,
    TicketReplyData,
)
from oxii.modules.support.service import SupportService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def resolve_correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


class NoStoreRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_handler = super().get_route_handler()

        async def handler(request: Request) -> Response:
            request_id = resolve_correlation_id(request)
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


router = APIRouter(tags=["support"], route_class=NoStoreRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_support_service(session_factory: SessionFactory) -> SupportService:
    return SupportService(session_factory=session_factory)


Service = Annotated[SupportService, Depends(get_support_service)]


def require_user(identity: CurrentIdentity) -> Identity:
    if identity.role != "USER":
        raise ForbiddenError("Verified USER account required")
    return identity


def require_admin(identity: CurrentIdentity) -> Identity:
    if identity.role != "ADMIN":
        raise ForbiddenError("Platform ADMIN access required")
    return identity


UserIdentity = Annotated[Identity, Depends(require_user)]
AdminIdentity = Annotated[Identity, Depends(require_admin)]


@router.post(
    "/support/requests",
    response_model=Envelope[SupportRequestData],
    summary="Buka tiket dukungan dengan kode insiden",
)
async def open_support_request(
    *,
    request: Request,
    body: OpenSupportRequestBody,
    idempotency_key: IdempotencyKey,
    identity: UserIdentity,
    service: Service,
) -> Envelope[SupportRequestData]:
    request_id = resolve_correlation_id(request)
    data = await service.open_request(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/support/requests",
    response_model=Envelope[SupportRequestListData],
    summary="Daftar tiket dukungan milik USER",
)
async def list_support_requests(
    *,
    request: Request,
    identity: UserIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[SupportRequestListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_requests(identity=identity, limit=limit, offset=offset)
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/support/requests/{request_id}",
    response_model=Envelope[SupportTicketDetailData],
    summary="Rincian tiket dan balasan; hanya pembuka tiket yang dapat membaca",
)
async def get_support_request(
    *,
    request: Request,
    request_id: str,
    identity: UserIdentity,
    service: Service,
) -> Envelope[SupportTicketDetailData]:
    correlation_id = resolve_correlation_id(request)
    data = await service.get_ticket(identity=identity, request_id=request_id)
    return Envelope(data=data, request_id=correlation_id)


@router.post(
    "/support/tickets/{ticket_id}/redactions",
    response_model=Envelope[RedactionData],
    summary="Simpan ringkasan tersunting tanpa kredensial atau token",
)
async def redact_support_ticket(
    *,
    request: Request,
    ticket_id: str,
    body: RedactTicketBody,
    idempotency_key: IdempotencyKey,
    identity: UserIdentity,
    service: Service,
) -> Envelope[RedactionData]:
    request_id = resolve_correlation_id(request)
    data = await service.redact_ticket(
        identity=identity,
        ticket_id=ticket_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/support/access-requests",
    response_model=Envelope[AccessRequestData],
    summary="Ajukan permintaan akses dukungan terbatas untuk tiket sendiri",
)
async def create_access_request(
    *,
    request: Request,
    body: AccessRequestBody,
    idempotency_key: IdempotencyKey,
    identity: UserIdentity,
    service: Service,
) -> Envelope[AccessRequestData]:
    request_id = resolve_correlation_id(request)
    data = await service.create_access_request(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/tickets",
    response_model=Envelope[AdminTicketListData],
    summary="Daftar tiket pada tenant dengan grant aktif untuk ADMIN",
)
async def admin_list_tickets(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[AdminTicketListData]:
    request_id = resolve_correlation_id(request)
    data = await service.admin_list_tickets(
        identity=identity, correlation_id=request_id, limit=limit, offset=offset
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/tickets/{ticket_id}",
    response_model=Envelope[AdminTicketDetailData],
    summary="Rincian tiket sebagai ADMIN melalui akses terbatas",
)
async def admin_get_ticket(
    *,
    request: Request,
    ticket_id: str,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[AdminTicketDetailData]:
    request_id = resolve_correlation_id(request)
    data = await service.admin_get_ticket(
        identity=identity, ticket_id=ticket_id, correlation_id=request_id
    )
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/tickets/{ticket_id}/replies",
    response_model=Envelope[TicketReplyData],
    summary="Balas tiket USER sebagai ADMIN; lampiran disaring dari rahasia",
)
async def admin_reply_ticket(
    *,
    request: Request,
    ticket_id: str,
    body: TicketReplyBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[TicketReplyData]:
    request_id = resolve_correlation_id(request)
    data = await service.admin_reply(
        identity=identity,
        ticket_id=ticket_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)
