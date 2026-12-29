"""Durable fixed-window rate limiting for authentication attempts.

Counters live in PostgreSQL beside the auth records they protect, so a Redis
outage cannot silently disable credential and enumeration defences.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.logging import get_logger
from oxii.modules.auth import repository as repo
from oxii.modules.auth.tokens import bucket_key

WINDOW_SECONDS = 3600

logger = get_logger("oxii.auth_rate_limit")


class AuthRateLimiter:
    def __init__(self, *, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def consume(self, *, scope: str, identifier: str, limit: int) -> bool:
        """Return ``True`` when the caller is still inside the allowed window."""
        async with self._session_factory() as session, session.begin():
            hits = await repo.consume_rate_limit_bucket(
                session,
                bucket=bucket_key(scope, identifier),
                window_seconds=WINDOW_SECONDS,
                now=datetime.now(UTC),
            )
        return hits <= limit

    async def prune(self, *, limit: int) -> dict[str, int]:
        async with self._session_factory() as session, session.begin():
            return await repo.prune_expired_records(session, limit=limit)
