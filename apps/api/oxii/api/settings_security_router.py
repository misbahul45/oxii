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
from oxii.modules.settings_security.schemas import (
    ConsentEnforcementResponse,
    ConsentMutationResponse,
    ConsentOverviewResponse,
    ConsentRequestLookupResponse,
    GrantConsentRequest,
    RevokeAiConsentRequest,
    RevokeConsentRequest,
)
from oxii.modules.settings_security.service import SettingsSecurityService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def _resolve_correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


class NoStoreConsentRoute(APIRoute):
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


settings_security_router = APIRouter(tags=["settings-security"], route_class=NoStoreConsentRoute)
settings_consent_router = APIRouter(tags=["settings-security"], route_class=NoStoreConsentRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_settings_security_service(session_factory: SessionFactory) -> SettingsSecurityService:
    return SettingsSecurityService(session_factory=session_factory)


Service = Annotated[SettingsSecurityService, Depends(get_settings_security_service)]


@settings_security_router.get(
    "/consents",
    response_model=ConsentOverviewResponse,
    summary="List current consent states and append-only decision history",
)
async def list_consents(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ConsentOverviewResponse:
    request_id = _resolve_correlation_id(request)
    data = await service.get_overview(identity=identity, history_limit=limit)
    return ConsentOverviewResponse(data=data, request_id=request_id)


@settings_security_router.post(
    "/requests",
    response_model=ConsentMutationResponse,
    summary="Revoke an optional processing consent",
)
async def revoke_optional_consent(
    *,
    request: Request,
    body: RevokeConsentRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> ConsentMutationResponse:
    request_id = _resolve_correlation_id(request)
    data = await service.revoke_optional_consent(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return ConsentMutationResponse(data=data, request_id=request_id)


@settings_consent_router.post(
    "/revoke",
    response_model=ConsentMutationResponse,
    summary="Revoke an optional AI processing consent",
)
async def revoke_ai_consent(
    *,
    request: Request,
    body: RevokeAiConsentRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> ConsentMutationResponse:
    request_id = _resolve_correlation_id(request)
    data = await service.revoke_ai_consent(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return ConsentMutationResponse(data=data, request_id=request_id)


@settings_security_router.post(
    "/consents/{purpose}/grant",
    response_model=ConsentMutationResponse,
    summary="Grant a previously revoked optional consent",
)
async def grant_consent(
    *,
    request: Request,
    purpose: str,
    body: GrantConsentRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> ConsentMutationResponse:
    request_id = _resolve_correlation_id(request)
    data = await service.grant_consent(
        identity=identity,
        purpose_raw=purpose,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return ConsentMutationResponse(data=data, request_id=request_id)


@settings_security_router.get(
    "/consents/{purpose}/enforcement",
    response_model=ConsentEnforcementResponse,
    summary="Check whether optional processing is currently allowed for a purpose",
)
async def check_consent_enforcement(
    *,
    request: Request,
    purpose: str,
    identity: CurrentIdentity,
    service: Service,
) -> ConsentEnforcementResponse:
    request_id = _resolve_correlation_id(request)
    data = await service.check_enforcement(identity=identity, purpose_raw=purpose)
    return ConsentEnforcementResponse(data=data, request_id=request_id)


@settings_security_router.get(
    "/requests/{request_id}",
    response_model=ConsentRequestLookupResponse,
    summary="Look up a consent revocation record by request ID",
)
async def lookup_consent_request(
    *,
    request: Request,
    request_id: str,
    identity: CurrentIdentity,
    service: Service,
) -> ConsentRequestLookupResponse:
    correlation_id = _resolve_correlation_id(request)
    data = await service.lookup_request(identity=identity, request_id=request_id)
    return ConsentRequestLookupResponse(data=data, request_id=correlation_id)
