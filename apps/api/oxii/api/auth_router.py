"""Auth API router for the OXII backend.

Handles authentication and session management endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.logging import get_logger
from oxii.core.security import Identity
from oxii.modules.auth.schemas import LoginData, LoginRequest, LoginResponse, MeResponse, PublicUser
from oxii.modules.auth.service import AuthService

logger = get_logger("oxii.auth_api")

router = APIRouter(tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login with email and password",
)
async def login(
    *,
    request: Request,
    login_request: LoginRequest,
) -> LoginResponse:
    """Login with email and password.

    Returns a session token and user information.
    """
    settings = get_settings()
    session_factory = await get_session_factory()
    token, user = await AuthService(
        settings=settings,
        session_factory=session_factory,
    ).login(email=login_request.email, password=login_request.password)
    return LoginResponse(
        data=LoginData(token=token, user=user),
        request_id=request.headers.get("x-request-id", ""),
    )


@router.post(
    "/logout",
    summary="Logout and invalidate session",
)
async def logout(
    *,
    request: Request,
    identity: Identity = Depends(get_identity),
) -> JSONResponse:
    """Logout and invalidate the current session.

    In a production system, this would blacklist the token.
    For the starter, it simply returns a success response.
    """
    return {"data": {"logged_out": True}, "request_id": request.headers.get("x-request-id", "")}


@router.get(
    "/me",
    summary="Get current user information",
)
async def get_current_user(
    request: Request,
    identity: Identity = Depends(get_identity),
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
        request_id=request.headers.get("x-request-id", ""),
    )
