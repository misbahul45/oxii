"""Password recovery that never reveals whether an address is registered."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final, Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode, InvalidAuthTokenError
from oxii.core.security import hash_password, verify_password
from oxii.modules.accounts.models import User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth import repository as repo
from oxii.modules.auth.idempotency import IdempotencyGuard, normalize_key
from oxii.modules.auth.rate_limit import AuthRateLimiter
from oxii.modules.auth.tokens import (
    RESET_PURPOSE,
    derive_token,
    hash_token,
    require_secret,
    secret_fingerprint,
)

REQUEST_OPERATION = "password_reset_request"
CONFIRM_OPERATION = "password_reset_confirm"

RequestOutcome = Literal["reset_requested"]
ConfirmOutcome = Literal["password_reset"]
REQUESTED: Final[RequestOutcome] = "reset_requested"
RESET: Final[ConfirmOutcome] = "password_reset"


@dataclass(frozen=True, slots=True)
class ResetRequestOutcome:
    status: RequestOutcome
    delivery_id: uuid.UUID | None


class PasswordRecoveryService:
    def __init__(
        self, *, settings: Settings, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._guard = IdempotencyGuard(
            session_factory=session_factory,
            ttl_seconds=settings.auth_idempotency_ttl_seconds,
        )
        self._limiter = AuthRateLimiter(session_factory=session_factory)

    async def request(self, *, email: str, idempotency_key: str) -> ResetRequestOutcome:
        key = normalize_key(idempotency_key)
        secret = require_secret(self._settings.session_secret_value)
        request_hash = secret_fingerprint(REQUEST_OPERATION, email, secret=secret)
        replay = await self._guard.replay(
            key=key, operation=REQUEST_OPERATION, request_hash=request_hash
        )
        if replay is not None:
            return ResetRequestOutcome(status=REQUESTED, delivery_id=None)

        within_limit = await self._limiter.consume(
            scope="password_reset",
            identifier=email,
            limit=self._settings.auth_reset_rate_limit_per_hour,
        )
        delivery_id: uuid.UUID | None = None
        if within_limit:
            delivery_id = await self._persist(
                email=email, key=key, request_hash=request_hash, secret=secret
            )
        else:
            await self._record_suppressed(key=key, request_hash=request_hash)

        if delivery_id is not None:
            return ResetRequestOutcome(status=REQUESTED, delivery_id=delivery_id)
        return ResetRequestOutcome(status=REQUESTED, delivery_id=None)

    async def _persist(
        self, *, email: str, key: str, request_hash: str, secret: str
    ) -> uuid.UUID | None:
        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                user = await repo.get_user_by_email(session, email)
                if user is None or user.status != "active" or user.email_verified_at is None:
                    await self._guard.record(
                        session,
                        key=key,
                        operation=REQUEST_OPERATION,
                        request_hash=request_hash,
                        outcome=REQUESTED,
                        user_id=user.id if user is not None else None,
                        tenant_id=user.tenant_id if user is not None else None,
                    )
                    return None

                await repo.revoke_open_tokens(
                    session, user_id=user.id, purpose=RESET_PURPOSE, revoked_at=now
                )
                token_id = uuid.uuid4()
                raw_token = derive_token(secret=secret, token_id=token_id, purpose=RESET_PURPOSE)
                await repo.create_auth_token(
                    session,
                    token_id=token_id,
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    purpose=RESET_PURPOSE,
                    token_hash=hash_token(raw_token),
                    expires_at=now + timedelta(seconds=self._settings.auth_reset_ttl_seconds),
                )
                delivery_id = uuid.uuid4()
                await repo.create_delivery(
                    session,
                    delivery_id=delivery_id,
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    token_id=token_id,
                    purpose=RESET_PURPOSE,
                    recipient=user.email,
                    next_attempt_at=now,
                )
                await create_audit_log(
                    session,
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    action="auth.password_reset_requested",
                    resource_type="user",
                    resource_id=str(user.id),
                )
                await self._guard.record(
                    session,
                    key=key,
                    operation=REQUEST_OPERATION,
                    request_hash=request_hash,
                    outcome=REQUESTED,
                    user_id=user.id,
                    tenant_id=user.tenant_id,
                )
                return delivery_id
        except IntegrityError:
            raced = await self._guard.resolve_race(
                key=key, operation=REQUEST_OPERATION, request_hash=request_hash
            )
            if raced is None:
                raise
            return None

    async def _record_suppressed(self, *, key: str, request_hash: str) -> None:
        async with self._session_factory() as session, session.begin():
            await self._guard.record(
                session,
                key=key,
                operation=REQUEST_OPERATION,
                request_hash=request_hash,
                outcome=REQUESTED,
            )

    async def confirm(self, *, token: str, password: str, idempotency_key: str) -> ConfirmOutcome:
        key = normalize_key(idempotency_key)
        secret = require_secret(self._settings.session_secret_value)
        token_hash = hash_token(token)
        request_hash = secret_fingerprint(CONFIRM_OPERATION, token_hash, password, secret=secret)
        replay = await self._guard.replay(
            key=key, operation=CONFIRM_OPERATION, request_hash=request_hash
        )
        if replay is not None:
            return RESET

        now = datetime.now(UTC)
        user_id: uuid.UUID
        try:
            async with self._session_factory() as session, session.begin():
                record = await repo.get_token_by_hash(
                    session, token_hash=token_hash, purpose=RESET_PURPOSE, for_update=True
                )
                if (
                    record is None
                    or record.consumed_at is not None
                    or record.revoked_at is not None
                    or record.expires_at <= now
                ):
                    raise InvalidAuthTokenError()
                user = await repo.lock_user(session, record.user_id)
                if user is None or user.status != "active":
                    raise InvalidAuthTokenError()
                password_hash = await asyncio.to_thread(hash_password, password)
                user.password_hash = password_hash
                record.consumed_at = now
                await repo.revoke_open_tokens(
                    session,
                    user_id=user.id,
                    purpose=RESET_PURPOSE,
                    revoked_at=now,
                    keep_token_id=record.id,
                )
                await repo.revoke_user_sessions(
                    session,
                    user_id=user.id,
                    reason="password_reset",
                    revoked_at=now,
                )
                await create_audit_log(
                    session,
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    action="auth.password_reset_completed",
                    resource_type="user",
                    resource_id=str(user.id),
                )
                await self._guard.record(
                    session,
                    key=key,
                    operation=CONFIRM_OPERATION,
                    request_hash=request_hash,
                    outcome=RESET,
                    user_id=user.id,
                    tenant_id=user.tenant_id,
                )
                user_id = user.id
        except IntegrityError:
            raced = await self._guard.resolve_race(
                key=key, operation=CONFIRM_OPERATION, request_hash=request_hash
            )
            if raced is None:
                raise
            return RESET

        await self._confirm_reset(user_id=user_id, password=password)
        return RESET

    async def _confirm_reset(self, *, user_id: uuid.UUID, password: str) -> None:
        async with self._session_factory() as session:
            user = await session.get(User, user_id)
            stored = user.password_hash if user is not None else ""
        if not stored or not verify_password(password, stored):
            raise AppError(ErrorCode.INTERNAL_ERROR, "Password reset could not be confirmed", 500)
