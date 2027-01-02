"""Dependency injection for the OXII FastAPI application."""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.errors import ForbiddenError, UnauthorizedError
from oxii.core.security import Identity, decode_session_token
from oxii.modules.auth.service import AuthService


async def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    factory: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "session_factory", None
    )
    if factory is not None:
        return factory
    settings = get_settings()
    engine = create_engine(settings)
    return create_session_factory(engine)


async def get_identity(
    request: Request,
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> Identity:
    authorization = request.headers.get("authorization")
    scheme, separator, token = authorization.partition(" ") if authorization else ("", "", "")
    if scheme.lower() != "bearer" or not separator or not token:
        raise UnauthorizedError()
    settings = get_settings()
    identity = decode_session_token(token, settings.session_secret_value)
    resolved = await AuthService(
        settings=settings,
        session_factory=session_factory,
    ).resolve_identity(identity)
    enforce_platform_boundary(resolved.role, request.method, request.url.path)
    return resolved


def enforce_platform_boundary(role: str, method: str, path: str) -> None:
    platform = path.startswith("/api/v1/admin/") or (
        method == "POST"
        and path
        in {
            "/api/v1/administration/requests",
            "/api/v1/accounts",
            "/api/v1/adjustments",
            "/api/v1/tickets",
        }
    )
    if platform:
        if role != "ADMIN":
            raise ForbiddenError("Platform account required")
        return
    if (
        role == "ADMIN"
        and path != "/api/v1/plans"
        and not path.startswith(("/api/v1/auth/", "/api/v1/plans/"))
    ):
        raise ForbiddenError("Platform accounts cannot access customer resources")
