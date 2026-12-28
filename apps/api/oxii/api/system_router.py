"""System API router for the OXII backend.

Handles system status, health checks, and administrative endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.dependencies import get_identity
from oxii.core.logging import get_logger
from oxii.core.security import Identity
from oxii.infrastructure.redis.service import create_redis_service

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
    engine = None
    try:
        engine = create_engine(settings)
        async with create_session_factory(engine)() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        ready = False
        logger.warning("postgres_unready", error_type=type(exc).__name__)
    finally:
        if engine is not None:
            await engine.dispose()

    # Check Redis connectivity through the configured provider
    redis_service = create_redis_service(settings)
    try:
        if not await redis_service.health():
            ready = False
            logger.warning("redis_unready", error_type="RedisHealthCheckFailed")
    finally:
        await redis_service.close()

    status = "ready" if ready else "not_ready"
    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": status,
            "database": "postgresql",
            "redis": "redis",
        },
    )
