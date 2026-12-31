"""Dependency injection for the OXII FastAPI application."""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.errors import ForbiddenError, UnauthorizedError
from oxii.core.security import Identity, decode_session_token
from oxii.modules.auth.service import AuthService


async def get_session_factory() -> async_sessionmaker[AsyncSession]:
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
    if resolved.role == "ADMIN":
        path = request.url.path
        allowed = ("/api/v1/auth/", "/api/v1/admin/", "/api/v1/plans/")
        if path != "/api/v1/plans" and not path.startswith(allowed):
            raise ForbiddenError("Platform accounts cannot access customer resources")
    return resolved
