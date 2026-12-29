"""Public registration endpoint for the authentication lifecycle."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import AppError, ErrorCode
from oxii.core.logging import get_logger
from oxii.infrastructure.qstash.receiver import verify_qstash_signature
from oxii.modules.auth.mail import AuthMailer
from oxii.modules.auth.rate_limit import AuthRateLimiter
from oxii.modules.auth.registration import RegistrationService
from oxii.modules.auth.schemas import (
    AuthMaintenanceData,
    AuthMaintenanceRequest,
    AuthMaintenanceResponse,
    RegistrationData,
    RegistrationRequest,
    RegistrationResponse,
)

logger = get_logger("oxii.auth_delivery")

router = APIRouter(tags=["authentication"])
internal_router = APIRouter(tags=["internal"], include_in_schema=False)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_registration_service(session_factory: SessionFactory) -> RegistrationService:
    return RegistrationService(settings=get_settings(), session_factory=session_factory)


def get_auth_mailer(session_factory: SessionFactory) -> AuthMailer:
    return AuthMailer(settings=get_settings(), session_factory=session_factory)


async def dispatch_auth_email(mailer: AuthMailer, delivery_id: uuid.UUID) -> None:
    try:
        await mailer.dispatch(delivery_id)
    except Exception as exc:
        logger.warning(
            "auth_email_dispatch_failed",
            delivery_id=str(delivery_id),
            error_type=type(exc).__name__,
        )


@router.post(
    "/requests",
    response_model=RegistrationResponse,
    status_code=202,
    summary="Register an email address and password",
)
async def request_authentication(
    *,
    request: Request,
    body: RegistrationRequest,
    idempotency_key: IdempotencyKey,
    background: BackgroundTasks,
    service: Annotated[RegistrationService, Depends(get_registration_service)],
    mailer: Annotated[AuthMailer, Depends(get_auth_mailer)],
) -> RegistrationResponse:
    client_ip = request.client.host if request.client is not None else ""
    outcome = await service.request(
        email=body.email,
        password=body.password,
        idempotency_key=idempotency_key,
        client_ip=client_ip,
    )
    if outcome.delivery_id is not None:
        background.add_task(dispatch_auth_email, mailer, outcome.delivery_id)
    return RegistrationResponse(
        data=RegistrationData(status=outcome.status),
        request_id=get_request_id(request.scope),
    )


@internal_router.post("/deliveries/retry", response_model=AuthMaintenanceResponse)
async def retry_auth_deliveries(
    request: Request,
    session_factory: SessionFactory,
    mailer: Annotated[AuthMailer, Depends(get_auth_mailer)],
) -> AuthMaintenanceResponse:
    body = await request.body()
    settings = get_settings()
    verify_qstash_signature(
        settings=settings,
        signature=request.headers.get("upstash-signature"),
        raw_body=body,
        url=f"{settings.api_base_url.rstrip('/')}/internal/auth/deliveries/retry",
    )
    try:
        payload = AuthMaintenanceRequest.model_validate_json(body or b"{}")
    except ValidationError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid maintenance body", 422) from exc
    limiter = AuthRateLimiter(session_factory=session_factory)
    delivered = await mailer.retry_due(limit=payload.limit)
    pruned = await limiter.prune(limit=payload.limit)
    return AuthMaintenanceResponse(
        data=AuthMaintenanceData(delivered=delivered, pruned=pruned),
        request_id=get_request_id(request.scope),
    )
