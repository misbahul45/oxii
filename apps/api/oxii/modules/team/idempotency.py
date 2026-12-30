from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import AppError, ErrorCode, IdempotencyConflictError
from oxii.modules.team.models import TeamIdempotencyRecord

MAX_IDEMPOTENCY_KEY_LENGTH = 200


def normalize_key(raw: str) -> str:
    key = raw.strip()
    if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Idempotency-Key must be a non-empty value of at most 200 characters",
            422,
        )
    return key


def request_fingerprint(*parts: object) -> str:
    serialized = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def assert_matches(record: TeamIdempotencyRecord, *, operation: str, request_hash: str) -> None:
    if record.operation != operation or record.request_hash != request_hash:
        raise IdempotencyConflictError()


class TeamIdempotencyGuard:
    def __init__(
        self, *, session_factory: async_sessionmaker[AsyncSession], ttl_seconds: int
    ) -> None:
        self._session_factory = session_factory
        self._ttl_seconds = ttl_seconds

    async def get(
        self, session: AsyncSession, *, actor_user_id: uuid.UUID, key: str
    ) -> TeamIdempotencyRecord | None:
        result = await session.execute(
            select(TeamIdempotencyRecord).where(
                TeamIdempotencyRecord.actor_user_id == actor_user_id,
                TeamIdempotencyRecord.idempotency_key == key,
                TeamIdempotencyRecord.expires_at > func.now(),
            )
        )
        return result.scalar_one_or_none()

    async def replay(
        self,
        *,
        actor_user_id: uuid.UUID,
        key: str,
        operation: str,
        request_hash: str,
    ) -> TeamIdempotencyRecord | None:
        async with self._session_factory() as session:
            record = await self.get(session, actor_user_id=actor_user_id, key=key)
        if record is None:
            return None
        assert_matches(record, operation=operation, request_hash=request_hash)
        return record

    async def record(
        self,
        session: AsyncSession,
        *,
        actor_user_id: uuid.UUID,
        key: str,
        operation: str,
        request_hash: str,
        response_status: int,
        response_payload: dict[str, Any],
    ) -> TeamIdempotencyRecord:
        await session.execute(
            delete(TeamIdempotencyRecord).where(
                TeamIdempotencyRecord.actor_user_id == actor_user_id,
                TeamIdempotencyRecord.idempotency_key == key,
                TeamIdempotencyRecord.expires_at <= func.now(),
            )
        )
        entry = TeamIdempotencyRecord(
            actor_user_id=actor_user_id,
            idempotency_key=key,
            operation=operation,
            request_hash=request_hash,
            response_status=response_status,
            response_payload=response_payload,
            expires_at=datetime.now(UTC) + timedelta(seconds=self._ttl_seconds),
        )
        session.add(entry)
        await session.flush()
        return entry

    async def resolve_race(
        self,
        *,
        actor_user_id: uuid.UUID,
        key: str,
        operation: str,
        request_hash: str,
    ) -> TeamIdempotencyRecord | None:
        return await self.replay(
            actor_user_id=actor_user_id,
            key=key,
            operation=operation,
            request_hash=request_hash,
        )
