"""Idempotency guard for authentication mutations.

One key produces one effect. Replays return the recorded outcome; the same key
with different content returns a conflict instead of silently succeeding.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import AppError, ErrorCode, IdempotencyConflictError
from oxii.modules.auth import repository as repo
from oxii.modules.auth.models import AuthIdempotencyRecord

MAX_IDEMPOTENCY_KEY_LENGTH = 200


@dataclass(frozen=True, slots=True)
class RecordedOutcome:
    outcome: str
    user_id: uuid.UUID | None
    tenant_id: uuid.UUID | None


def normalize_key(raw: str) -> str:
    key = raw.strip()
    if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Idempotency-Key must be a non-empty value of at most 200 characters",
            422,
        )
    return key


def assert_matches(record: AuthIdempotencyRecord, *, operation: str, request_hash: str) -> None:
    if record.operation != operation or record.request_hash != request_hash:
        raise IdempotencyConflictError()


class IdempotencyGuard:
    def __init__(
        self, *, session_factory: async_sessionmaker[AsyncSession], ttl_seconds: int
    ) -> None:
        self._session_factory = session_factory
        self._ttl_seconds = ttl_seconds

    async def replay(
        self, *, key: str, operation: str, request_hash: str
    ) -> RecordedOutcome | None:
        async with self._session_factory() as session:
            record = await repo.get_idempotency_record(session, key)
        if record is None:
            return None
        assert_matches(record, operation=operation, request_hash=request_hash)
        return RecordedOutcome(
            outcome=record.outcome,
            user_id=record.user_id,
            tenant_id=record.tenant_id,
        )

    async def record(
        self,
        session: AsyncSession,
        *,
        key: str,
        operation: str,
        request_hash: str,
        outcome: str,
        user_id: uuid.UUID | None = None,
        tenant_id: uuid.UUID | None = None,
    ) -> None:
        await repo.create_idempotency_record(
            session,
            key=key,
            operation=operation,
            request_hash=request_hash,
            outcome=outcome,
            user_id=user_id,
            tenant_id=tenant_id,
            expires_at=datetime.now(UTC) + timedelta(seconds=self._ttl_seconds),
        )

    async def resolve_race(
        self, *, key: str, operation: str, request_hash: str
    ) -> RecordedOutcome | None:
        return await self.replay(key=key, operation=operation, request_hash=request_hash)
