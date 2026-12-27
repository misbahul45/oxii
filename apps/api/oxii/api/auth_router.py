"""Auth API router for the OXII backend.

Handles authentication and session management endpoints.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode
from oxii.core.logging import get_logger
from oxii.core.security import Identity, create_session_token, verify_password
from oxii.modules.auth.repository import get_user_by_email

logger = get_logger("oxii.auth_api")

router = APIRouter(tags=["auth"])


@router.post(
    "/login",
    response_model=dict[str, Any],
    summary="Login with email and password",
)
async def login(
    *,
    request: Request,
    email: str,
    password: str,
) -> JSONResponse:
    """Login with email and password.

    Returns a session token and user information.
    """
    settings = get_settings()

    # Get user by email
    session_factory = await get_session_factory()
    session = await session_factory()

    user = await get_user_by_email(session, email=email.lower().strip())
    if user is None:
        raise AppError(ErrorCode.INVALID_CREDENTIALS, "Invalid credentials", 401)

    # Verify password
    if not verify_password(password, user.password_hash):
        raise AppError(ErrorCode.INVALID_CREDENTIALS, "Invalid credentials", 401)

    # Create session token
    identity = Identity(
        user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        role=user.role,
    )

    token = create_session_token(
        user_id=identity.user_id,
        tenant_id=identity.tenant_id,
        email=identity.email,
        role=identity.role,
        secret=settings.session_secret_value,
        ttl_seconds=settings.session_ttl_seconds,
    )

    # Build response
    response_data = {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.session_ttl_seconds,
        "user": {
            "id": str(user.id),
            "tenant_id": str(user.tenant_id),
            "email": user.email,
            "role": user.role,
        },
    }

    # Set cookie if needed (HttpOnly, Secure, SameSite)
    # For now, return token in JSON body

    return JSONResponse(
        content=response_data,
        headers={"x-request-id": request.headers.get("x-request-id", "")},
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
    return JSONResponse(
        content={
            "message": "Successfully logged out",
            "request_id": request.headers.get("x-request-id", ""),
        }
    )


@router.get(
    "/me",
    summary="Get current user information",
)
async def get_current_user(
    identity: Identity = Depends(get_identity),
) -> dict[str, Any]:
    """Get the current authenticated user's information.

    Returns user details including ID, tenant, email, and role.
    """
    return {
        "id": str(identity.user_id),
        "tenant_id": str(identity.tenant_id),
        "email": identity.email,
        "role": identity.role,
    }