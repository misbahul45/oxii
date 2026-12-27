"""System API router for the OXII backend.

Handles system status, health checks, and administrative endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.dependencies import get_identity
from oxii.core.logging import get_logger
from oxii.core.security import Identity

logger = get_logger("oxii.system_api")

router = APIRouter(tags=["system"])


@router.get(
    "/status",
    summary="Get system status",
)
async def system_status(
    identity: Identity = Depends(get_identity),
) -> JSONResponse:
    """Get system status including environment and configuration summary.

    Returns basic system information safe for public consumption.
    """
    settings = get_settings()

    return JSONResponse(
        content={
            "status": "ok",
            "environment": settings.app_env.value,
            "app_name": settings.app_name,
            "app_version": settings.app_version,
        },
    )


@router.get(
    "/ready",
    summary="Check if required infrastructure is ready",
)
async def ready_check() -> JSONResponse:
    """Check if required infrastructure is ready.

    Verifies PostgreSQL and Redis connectivity.
    """
    settings = get_settings()
    ready = True

    # Check PostgreSQL connectivity
    try:
        engine = create_engine(settings)
        async with create_session_factory(engine)() as session:
            await session.execute("SELECT 1")
    except Exception as exc:
        ready = False
        logger.warning("postgres_unready", error=str(exc))

    # Check Redis connectivity
    try:
        import redis as redis_lib

        r = redis_lib.Redis.from_url(settings.redis_url)
        r.ping()
    except Exception as exc:
        ready = False
        logger.warning("redis_unready", error=str(exc))

    status = "ready" if ready else "not_ready"
    return JSONResponse(
        content={
            "status": status,
            "database": "postgresql",
            "redis": "redis",
        },
    )