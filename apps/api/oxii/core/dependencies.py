"""Dependency injection for the OXII FastAPI application."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import Request

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.security import Identity


async def get_identity(request: Request) -> Identity:
    """Extract user identity from the request.

    In a production setup, this would parse authentication tokens,
    session cookies, or headers. For now, returns a default identity.
    """
    # Try to get identity from various sources
    authorization = request.headers.get("authorization")
    if authorization and authorization.startswith("Bearer "):
        # Placeholder: return a basic identity
        from uuid import UUID

        return Identity(
            user_id=UUID("00000000-0000-0000-0000-000000000001"),
            tenant_id=UUID("00000000-0000-0000-0000-000000000001"),
            email="demo@oxii.local",
            role="user",
            source="header",
        )

    # Default demo identity
    from uuid import UUID

    return Identity(
        user_id=UUID("00000000-0000-0000-0000-000000000001"),
        tenant_id=UUID("00000000-0000-0000-0000-000000000001"),
        email="demo@oxii.local",
        role="user",
        source="default",
    )


async def get_session_factory() -> AsyncGenerator:
    """Get a database session factory.

    Returns an async session factory that can be used to create
    database sessions for the current request.
    """
    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)

    async with factory() as session:
        yield session
