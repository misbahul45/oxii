"""Auth API router for the OXII backend.

Handles authentication and session management endpoints.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.authentication_router import dispatch_auth_email, get_auth_mailer
from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.modules.auth.mail import AuthMailer
from oxii.modules.auth.recovery import PasswordRecoveryService
from oxii.modules.auth.schemas import (
    AccountDeactivateData,
    AccountDeactivateResponse,
    EmailVerifyData,
    EmailVerifyRequest,
    EmailVerifyResponse,
    LoginData,
    LoginRequest,
    LoginResponse,
    MeResponse,
    PasswordResetConfirmData,
    PasswordResetConfirmRequest,
    PasswordResetConfirmResponse,
    PasswordResetData,
    PasswordResetRequest,
    PasswordResetResponse,
    PublicUser,
    SessionRevokeData,
    SessionRevokeRequest,
    SessionRevokeResponse,
)
from oxii.modules.auth.service import AuthService
from oxii.modules.auth.verification import EmailVerificationService

router = APIRouter(tags=["auth"])

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_auth_service(session_factory: SessionFactory) -> AuthService:
    return AuthService(settings=get_settings(), session_factory=session_factory)


def get_verification_service(session_factory: SessionFactory) -> EmailVerificationService:
    return EmailVerificationService(settings=get_settings(), session_factory=session_factory)


def get_recovery_service(session_factory: SessionFactory) -> PasswordRecoveryService:
    return PasswordRecoveryService(settings=get_settings(), session_factory=session_factory)


def require_recovery_enabled() -> None:
    if get_settings().auth_instant_activation:
        raise AppError(ErrorCode.NOT_READY, "Password recovery is paused", 410)


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login with email and password",
)
async def login(
    *,
    request: Request,
    login_request: LoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> LoginResponse:
    """Login with email and password.

    Returns a session token and user information.
    """
    grant = await service.login(email=login_request.email, password=login_request.password)
    return LoginResponse(
        data=LoginData(token=grant.token, session_id=grant.session_id, user=grant.user),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/logout",
    summary="Logout and invalidate the current session",
)
async def logout(
    request: Request,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict[str, object]:
    """Revoke the caller's current session and record the action."""
    await service.logout(identity)
    return {"data": {"logged_out": True}, "request_id": get_request_id(request.scope)}


@router.get(
    "/me",
    summary="Get current user information",
)
async def get_current_user(
    request: Request,
    identity: Annotated[Identity, Depends(get_identity)],
) -> MeResponse:
    """Get the current authenticated user's information.

    Returns user details including ID, tenant, email, and role.
    """
    return MeResponse(
        data=PublicUser(
            id=identity.user_id,
            tenant_id=identity.tenant_id,
            email=identity.email,
            role=identity.role,
        ),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/email/verify",
    response_model=EmailVerifyResponse,
    summary="Verify an email address with a single-use token",
)
async def verify_email(
    *,
    request: Request,
    body: EmailVerifyRequest,
    idempotency_key: IdempotencyKey,
    service: Annotated[EmailVerificationService, Depends(get_verification_service)],
) -> EmailVerifyResponse:
    status = await service.verify(token=body.token, idempotency_key=idempotency_key)
    return EmailVerifyResponse(
        data=EmailVerifyData(status=status),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/password/reset",
    response_model=PasswordResetResponse,
    responses={410: {"description": "Password recovery is paused"}},
    status_code=202,
    summary="Request a password reset link",
)
async def request_password_reset(
    *,
    request: Request,
    body: PasswordResetRequest,
    idempotency_key: IdempotencyKey,
    background: BackgroundTasks,
    service: Annotated[PasswordRecoveryService, Depends(get_recovery_service)],
    mailer: Annotated[AuthMailer, Depends(get_auth_mailer)],
) -> PasswordResetResponse:
    require_recovery_enabled()
    outcome = await service.request(email=body.email, idempotency_key=idempotency_key)
    if outcome.delivery_id is not None:
        background.add_task(dispatch_auth_email, mailer, outcome.delivery_id)
    return PasswordResetResponse(
        data=PasswordResetData(status=outcome.status),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/password/reset/confirm",
    response_model=PasswordResetConfirmResponse,
    responses={410: {"description": "Password recovery is paused"}},
    summary="Complete a password reset with a single-use token",
)
async def confirm_password_reset(
    *,
    request: Request,
    body: PasswordResetConfirmRequest,
    idempotency_key: IdempotencyKey,
    service: Annotated[PasswordRecoveryService, Depends(get_recovery_service)],
) -> PasswordResetConfirmResponse:
    require_recovery_enabled()
    status = await service.confirm(
        token=body.token, password=body.password, idempotency_key=idempotency_key
    )
    return PasswordResetConfirmResponse(
        data=PasswordResetConfirmData(status=status),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/sessions/revoke",
    response_model=SessionRevokeResponse,
    summary="Revoke one of the caller's sessions",
)
async def revoke_session(
    *,
    request: Request,
    body: SessionRevokeRequest,
    idempotency_key: IdempotencyKey,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> SessionRevokeResponse:
    session_id = await service.revoke_session(
        identity=identity, session_id=body.session_id, idempotency_key=idempotency_key
    )
    return SessionRevokeResponse(
        data=SessionRevokeData(session_id=session_id, revoked=True),
        request_id=get_request_id(request.scope),
    )


@router.post(
    "/account/deactivate",
    response_model=AccountDeactivateResponse,
    summary="Deactivate the caller's account",
)
async def deactivate_account(
    *,
    request: Request,
    idempotency_key: IdempotencyKey,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AccountDeactivateResponse:
    retention_days = await service.deactivate_account(
        identity=identity, idempotency_key=idempotency_key
    )
    return AccountDeactivateResponse(
        data=AccountDeactivateData(status="deactivated", retention_days=retention_days),
        request_id=get_request_id(request.scope),
    )
