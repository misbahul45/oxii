from __future__ import annotations

import re
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.exception_handlers import app_error_handler, validation_error_handler
from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError
from oxii.core.security import Identity
from oxii.modules.onboarding.schemas import (
    OnboardingConfirmationRequest,
    OnboardingProfileRequest,
    OnboardingResponse,
)
from oxii.modules.onboarding.service import OnboardingService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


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
            response.headers["Cache-Control"] = "no-store"
            return response

        return handler


router = APIRouter(prefix="/onboarding", tags=["onboarding"], route_class=NoStoreRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def _correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


def get_onboarding_service(session_factory: SessionFactory) -> OnboardingService:
    return OnboardingService(settings=get_settings(), session_factory=session_factory)


Service = Annotated[OnboardingService, Depends(get_onboarding_service)]


@router.get("/profile", response_model=OnboardingResponse)
async def get_onboarding_profile(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
) -> OnboardingResponse:
    data = await service.get_profile(identity=identity)
    return OnboardingResponse(data=data, request_id=_correlation_id(request))


@router.post("/profile", response_model=OnboardingResponse)
async def save_onboarding_profile(
    *,
    request: Request,
    body: OnboardingProfileRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> OnboardingResponse:
    correlation_id = _correlation_id(request)
    data = await service.save_profile(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    return OnboardingResponse(data=data, request_id=correlation_id)


@router.post("/requests", response_model=OnboardingResponse)
async def confirm_onboarding(
    *,
    request: Request,
    body: OnboardingConfirmationRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> OnboardingResponse:
    correlation_id = _correlation_id(request)
    data = await service.confirm(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    return OnboardingResponse(data=data, request_id=correlation_id)
