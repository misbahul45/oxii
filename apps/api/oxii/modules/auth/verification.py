from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Final, Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode, InvalidAuthTokenError
from oxii.modules.accounts.models import User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth import repository as repo
from oxii.modules.auth.idempotency import IdempotencyGuard, normalize_key
from oxii.modules.auth.tokens import fingerprint, hash_token
from oxii.modules.workspaces.models import WorkspaceMembership

OPERATION = "email_verify"
Outcome = Literal["active"]
ACTIVE_STATUS: Final[Outcome] = "active"


class EmailVerificationService:
    def __init__(
        self, *, settings: Settings, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._guard = IdempotencyGuard(
            session_factory=session_factory,
            ttl_seconds=settings.auth_idempotency_ttl_seconds,
        )

    async def verify(self, *, token: str, idempotency_key: str) -> Outcome:
        key = normalize_key(idempotency_key)
        token_hash = hash_token(token)
        request_hash = fingerprint(OPERATION, token_hash)
        replay = await self._guard.replay(key=key, operation=OPERATION, request_hash=request_hash)
        if replay is not None:
            return ACTIVE_STATUS

        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                record = await repo.get_token_by_hash(
                    session, token_hash=token_hash, purpose="verify", for_update=True
                )
                if (
                    record is None
                    or record.consumed_at is not None
                    or record.revoked_at is not None
                    or record.expires_at <= now
                ):
                    raise InvalidAuthTokenError()
                user = await repo.lock_user(session, record.user_id)
                tenant = await repo.lock_tenant_by_id(session, record.tenant_id)
                if (
                    user is None
                    or tenant is None
                    or user.status not in {"pending_verification", "active"}
                ):
                    raise InvalidAuthTokenError()
                record.consumed_at = now
                user.status = ACTIVE_STATUS
                user.email_verified_at = user.email_verified_at or now
                if tenant.status == "pending_verification":
                    tenant.status = ACTIVE_STATUS
                membership = await repo.get_membership(
                    session, user_id=user.id, tenant_id=tenant.id
                )
                if membership is None:
                    session.add(
                        WorkspaceMembership(
                            tenant_id=tenant.id,
                            user_id=user.id,
                            role=user.role,
                            status=ACTIVE_STATUS,
                        )
                    )
                    await session.flush()
                await repo.revoke_open_tokens(
                    session,
                    user_id=user.id,
                    purpose="verify",
                    revoked_at=now,
                    keep_token_id=record.id,
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=user.id,
                    action="auth.email_verified",
                    resource_type="user",
                    resource_id=str(user.id),
                )
                await self._guard.record(
                    session,
                    key=key,
                    operation=OPERATION,
                    request_hash=request_hash,
                    outcome=ACTIVE_STATUS,
                    user_id=user.id,
                    tenant_id=tenant.id,
                )
                user_id = user.id
        except IntegrityError:
            raced = await self._guard.resolve_race(
                key=key, operation=OPERATION, request_hash=request_hash
            )
            if raced is None:
                raise
            return ACTIVE_STATUS

        await self._confirm_active(user_id)
        return ACTIVE_STATUS

    async def _confirm_active(self, user_id: uuid.UUID) -> None:
        async with self._session_factory() as session:
            user = await session.get(User, user_id)
            status = user.status if user is not None else None
            verified = user.email_verified_at is not None if user is not None else False
        if status != ACTIVE_STATUS or not verified:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Verification could not be confirmed", 500)
