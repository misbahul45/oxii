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
from oxii.core.errors import AppError
from oxii.core.security import Identity
from oxii.modules.notification_governance.schemas import (
    MarkNotificationReadRequest,
    NotificationListResponse,
    NotificationPreferencesResponse,
    NotificationReadResponse,
    NotificationRequestLookupResponse,
    UpdateNotificationPreferencesRequest,
)
from oxii.modules.notification_governance.service import NotificationsService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def _resolve_correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


class NoStoreNotificationsRoute(APIRoute):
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


notifications_router = APIRouter(tags=["notifications"], route_class=NoStoreNotificationsRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_notifications_service(session_factory: SessionFactory) -> NotificationsService:
    return NotificationsService(session_factory=session_factory)


Service = Annotated[NotificationsService, Depends(get_notifications_service)]


@notifications_router.get(
    "",
    response_model=NotificationListResponse,
    summary="List paginated notifications for the active account",
    include_in_schema=False,
)
@notifications_router.get(
    "/",
    response_model=NotificationListResponse,
    include_in_schema=False,
)
async def list_notifications(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    status: str | None = Query(default=None, max_length=16),
    category: str | None = Query(default=None, max_length=48),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> NotificationListResponse:
    request_id = get_request_id(request.scope)
    data = await service.list_notifications(
        identity=identity,
        status_raw=status,
        category_raw=category,
        limit=limit,
        offset=offset,
    )
    return NotificationListResponse(data=data, request_id=request_id)


@notifications_router.post(
    "/requests",
    response_model=NotificationReadResponse,
    summary="Mark a notification owned by the active account as read",
    include_in_schema=False,
)
async def mark_notification_read(
    *,
    request: Request,
    body: MarkNotificationReadRequest,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> NotificationReadResponse:
    request_id = get_request_id(request.scope)
    data = await service.mark_as_read(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return NotificationReadResponse(data=data, request_id=request_id)


@notifications_router.get(
    "/requests/{request_id}",
    response_model=NotificationRequestLookupResponse,
    summary="Lookup notification read status by correlation request ID",
)
async def lookup_notification_request(
    *,
    request: Request,
    request_id: str,
    identity: CurrentIdentity,
    service: Service,
) -> NotificationRequestLookupResponse:
    correlation_id = get_request_id(request.scope)
    data = await service.lookup_request(identity=identity, request_id=request_id)
    return NotificationRequestLookupResponse(data=data, request_id=correlation_id)


@notifications_router.get(
    "/preferences",
    response_model=NotificationPreferencesResponse,
    summary="Get per-user notification preferences across categories and channels",
)
async def get_notification_preferences(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
) -> NotificationPreferencesResponse:
    request_id = get_request_id(request.scope)
    data = await service.get_preferences(identity=identity)
    return NotificationPreferencesResponse(data=data, request_id=request_id)


@notifications_router.post(
    "/preferences",
    response_model=NotificationPreferencesResponse,
    summary="Update per-user notification preferences per category and channel",
    include_in_schema=False,
)
async def update_notification_preferences(
    *,
    request: Request,
    body: UpdateNotificationPreferencesRequest,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> NotificationPreferencesResponse:
    request_id = get_request_id(request.scope)
    data = await service.update_preferences(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return NotificationPreferencesResponse(data=data, request_id=request_id)
