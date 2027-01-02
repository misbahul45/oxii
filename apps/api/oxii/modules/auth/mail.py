"""Durable delivery of single-use authentication links.

A delivery row is committed in the same transaction as the token it belongs to,
so a transport failure never loses the intent to notify. A worker claims a row
by pushing its next-attempt timestamp into the future and only records an
outcome while that claim is still theirs, which keeps concurrent retries from
delivering twice. The link itself is re-derived from the token identifier, so a
retry resends the same single-use token instead of minting a second one.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Final, cast

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.logging import get_logger
from oxii.modules.auth.models import AuthEmailDelivery, AuthToken
from oxii.modules.auth.tokens import Purpose, derive_token, require_secret

logger = get_logger("oxii.auth_mail")

BACKOFF_BASE_SECONDS: Final[int] = 30
BACKOFF_MAX_SECONDS: Final[int] = 3600
ERROR_LABEL_MAX_LENGTH: Final[int] = 64
PENDING: Final[str] = "pending"
SENT: Final[str] = "sent"
FAILED: Final[str] = "failed"


async def _send(*, recipient: str, purpose: Purpose, token: str, delivery_id: str) -> None:
    from oxii.infrastructure.auth_mail import send_auth_email

    await send_auth_email(
        recipient=recipient,
        purpose=purpose,
        token=token,
        delivery_id=delivery_id,
    )


def _now() -> datetime:
    return datetime.now(UTC)


def backoff_seconds(attempts: int) -> int:
    return min(BACKOFF_MAX_SECONDS, BACKOFF_BASE_SECONDS * 2 ** max(0, attempts - 1))


def _label(value: str) -> str:
    return value[:ERROR_LABEL_MAX_LENGTH]


class ClaimedDelivery:
    __slots__ = ("attempts", "claim_until", "delivery_id", "purpose", "recipient", "token_id")

    def __init__(
        self,
        *,
        delivery_id: uuid.UUID,
        recipient: str,
        purpose: Purpose,
        token_id: uuid.UUID,
        attempts: int,
        claim_until: datetime,
    ) -> None:
        self.delivery_id = delivery_id
        self.recipient = recipient
        self.purpose = purpose
        self.token_id = token_id
        self.attempts = attempts
        self.claim_until = claim_until


class AuthMailer:
    def __init__(
        self, *, settings: Settings, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory

    async def dispatch(self, delivery_id: uuid.UUID) -> bool:
        claims = await self._claim(limit=1, delivery_id=delivery_id)
        if not claims:
            return False
        return await self._deliver_claim(claims[0])

    async def retry_due(self, *, limit: int) -> int:
        if self._settings.auth_instant_activation:
            return 0
        delivered = 0
        for claim in await self._claim(limit=limit):
            if await self._deliver_claim(claim):
                delivered += 1
        return delivered

    async def _deliver_claim(self, claim: ClaimedDelivery) -> bool:
        if claim.attempts >= self._settings.auth_delivery_max_attempts:
            await self._fail(claim, label="max_attempts")
            return False
        record = await self._load_token(claim.token_id)
        problem = self._token_problem(record)
        if problem is not None:
            await self._fail(claim, label=problem)
            return False
        if record is None:
            await self._fail(claim, label="token_missing")
            return False
        raw_token = derive_token(
            secret=require_secret(self._settings.session_secret_value),
            token_id=record.id,
            purpose=cast(Purpose, record.purpose),
        )
        try:
            await _send(
                recipient=claim.recipient,
                purpose=claim.purpose,
                token=raw_token,
                delivery_id=str(claim.delivery_id),
            )
        except Exception as exc:
            await self._release(claim, error_type=type(exc).__name__)
            return False
        return await self._complete(claim)

    async def _claim(
        self, *, limit: int, delivery_id: uuid.UUID | None = None
    ) -> list[ClaimedDelivery]:
        claim_until = _now() + timedelta(seconds=self._settings.auth_delivery_claim_seconds)
        claims: list[ClaimedDelivery] = []
        async with self._session_factory() as session, session.begin():
            statement = (
                select(AuthEmailDelivery)
                .where(
                    AuthEmailDelivery.status == PENDING,
                    AuthEmailDelivery.next_attempt_at <= func.now(),
                )
                .order_by(AuthEmailDelivery.next_attempt_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            if delivery_id is not None:
                statement = statement.filter(AuthEmailDelivery.id == delivery_id)
            records = (await session.execute(statement)).scalars().all()
            for record in records:
                record.next_attempt_at = claim_until
                claims.append(
                    ClaimedDelivery(
                        delivery_id=record.id,
                        recipient=record.recipient,
                        purpose=cast(Purpose, record.purpose),
                        token_id=record.token_id,
                        attempts=record.attempts,
                        claim_until=claim_until,
                    )
                )
        return claims

    async def _load_token(self, token_id: uuid.UUID) -> AuthToken | None:
        async with self._session_factory() as session:
            return await session.get(AuthToken, token_id)

    def _token_problem(self, record: AuthToken | None) -> str | None:
        if record is None:
            return "token_missing"
        if record.consumed_at is not None:
            return "token_consumed"
        if record.revoked_at is not None:
            return "token_revoked"
        if record.expires_at <= _now():
            return "token_expired"
        return None

    async def _complete(self, claim: ClaimedDelivery) -> bool:
        async with self._session_factory() as session, session.begin():
            result = await session.execute(
                update(AuthEmailDelivery)
                .where(
                    AuthEmailDelivery.id == claim.delivery_id,
                    AuthEmailDelivery.next_attempt_at == claim.claim_until,
                )
                .values(
                    status=SENT,
                    attempts=AuthEmailDelivery.attempts + 1,
                    last_error=None,
                )
            )
            return bool(cast(Any, result).rowcount)

    async def _release(self, claim: ClaimedDelivery, *, error_type: str) -> None:
        logger.warning(
            "auth_email_delivery_failed",
            delivery_id=str(claim.delivery_id),
            error_type=error_type,
        )
        attempts = claim.attempts + 1
        async with self._session_factory() as session, session.begin():
            await session.execute(
                update(AuthEmailDelivery)
                .where(
                    AuthEmailDelivery.id == claim.delivery_id,
                    AuthEmailDelivery.next_attempt_at == claim.claim_until,
                )
                .values(
                    attempts=attempts,
                    last_error=_label(error_type),
                    next_attempt_at=_now() + timedelta(seconds=backoff_seconds(attempts)),
                )
            )

    async def _fail(self, claim: ClaimedDelivery, *, label: str) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                update(AuthEmailDelivery)
                .where(
                    AuthEmailDelivery.id == claim.delivery_id,
                    AuthEmailDelivery.next_attempt_at == claim.claim_until,
                )
                .values(status=FAILED, last_error=_label(label))
            )
