"""Account registration that produces a pending-verification tenant and owner."""

from __future__ import annotations

import asyncio
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final, Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import RateLimitedError
from oxii.core.security import hash_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth import repository as repo
from oxii.modules.auth.idempotency import IdempotencyGuard, normalize_key
from oxii.modules.auth.rate_limit import AuthRateLimiter
from oxii.modules.auth.tokens import (
    VERIFY_PURPOSE,
    derive_token,
    hash_token,
    require_secret,
    secret_fingerprint,
)
from oxii.modules.workspaces.models import WorkspaceMembership

OPERATION = "register"
Outcome = Literal["pending_verification"]
PENDING_STATUS: Final[Outcome] = "pending_verification"


@dataclass(frozen=True, slots=True)
class PendingRegistration:
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    delivery_id: uuid.UUID


@dataclass(frozen=True, slots=True)
class RegistrationOutcome:
    status: Outcome
    delivery_id: uuid.UUID | None


class RegistrationService:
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

    async def request(
        self, *, email: str, password: str, idempotency_key: str, client_ip: str
    ) -> RegistrationOutcome:
        key = normalize_key(idempotency_key)
        secret = require_secret(self._settings.session_secret_value)
        request_hash = secret_fingerprint(OPERATION, email, password, secret=secret)
        replay = await self._guard.replay(key=key, operation=OPERATION, request_hash=request_hash)
        if replay is not None:
            return RegistrationOutcome(status=PENDING_STATUS, delivery_id=None)

        allowed = await self._limiter.consume(
            scope="registration",
            identifier=client_ip or "unknown",
            limit=self._settings.auth_registration_rate_limit_per_hour,
        )
        if not allowed:
            raise RateLimitedError("Too many registration attempts. Try again later.")

        password_hash = await asyncio.to_thread(hash_password, password)
        pending = await self._persist(
            email=email,
            password_hash=password_hash,
            key=key,
            request_hash=request_hash,
            secret=secret,
        )
        return RegistrationOutcome(
            status=PENDING_STATUS,
            delivery_id=pending.delivery_id if pending is not None else None,
        )

    async def _persist(
        self,
        *,
        email: str,
        password_hash: str,
        key: str,
        request_hash: str,
        secret: str,
    ) -> PendingRegistration | None:
        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                existing = await repo.get_user_by_email(session, email)
                if existing is not None:
                    await self._record_duplicate(
                        session,
                        existing=existing,
                        key=key,
                        request_hash=request_hash,
                    )
                    return None

                tenant, user, delivery_id = await self._create_pending_account(
                    session, email=email, password_hash=password_hash, secret=secret, now=now
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=user.id,
                    action="auth.registration_requested",
                    resource_type="user",
                    resource_id=str(user.id),
                )
                await self._guard.record(
                    session,
                    key=key,
                    operation=OPERATION,
                    request_hash=request_hash,
                    outcome=PENDING_STATUS,
                    user_id=user.id,
                    tenant_id=tenant.id,
                )
                return PendingRegistration(
                    user_id=user.id,
                    tenant_id=tenant.id,
                    delivery_id=delivery_id,
                )
        except IntegrityError:
            raced = await self._guard.resolve_race(
                key=key, operation=OPERATION, request_hash=request_hash
            )
            if raced is not None:
                return None
            if await self._record_race_duplicate(email=email, key=key, request_hash=request_hash):
                return None
            raise

    async def _create_pending_account(
        self, session: AsyncSession, *, email: str, password_hash: str, secret: str, now: datetime
    ) -> tuple[Tenant, User, uuid.UUID]:
        slug = f"ws-{secrets.token_hex(8)}"
        workspace = email.split("@")[0][:120] or "workspace"
        tenant = Tenant(name=workspace, slug=slug, status=PENDING_STATUS)
        session.add(tenant)
        await session.flush()
        user = User(
            tenant_id=tenant.id,
            email=email,
            password_hash=password_hash,
            role="owner",
            status=PENDING_STATUS,
        )
        session.add(user)
        await session.flush()
        session.add(
            WorkspaceMembership(
                tenant_id=tenant.id,
                user_id=user.id,
                role="owner",
                status="active",
            )
        )
        await session.flush()
        token_id = uuid.uuid4()
        raw_token = derive_token(secret=secret, token_id=token_id, purpose=VERIFY_PURPOSE)
        await repo.create_auth_token(
            session,
            token_id=token_id,
            tenant_id=tenant.id,
            user_id=user.id,
            purpose=VERIFY_PURPOSE,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(seconds=self._settings.auth_verification_ttl_seconds),
        )
        delivery_id = uuid.uuid4()
        await repo.create_delivery(
            session,
            delivery_id=delivery_id,
            tenant_id=tenant.id,
            user_id=user.id,
            token_id=token_id,
            purpose=VERIFY_PURPOSE,
            recipient=email,
            next_attempt_at=now,
        )
        return tenant, user, delivery_id

    async def _record_duplicate(
        self,
        session: AsyncSession,
        *,
        existing: User,
        key: str,
        request_hash: str,
    ) -> None:
        await create_audit_log(
            session,
            tenant_id=existing.tenant_id,
            user_id=existing.id,
            action="auth.registration_rejected",
            resource_type="user",
            resource_id=str(existing.id),
            details={"reason": "email_already_registered"},
        )
        await self._guard.record(
            session,
            key=key,
            operation=OPERATION,
            request_hash=request_hash,
            outcome=PENDING_STATUS,
            user_id=existing.id,
            tenant_id=existing.tenant_id,
        )

    async def _record_race_duplicate(self, *, email: str, key: str, request_hash: str) -> bool:
        try:
            async with self._session_factory() as session, session.begin():
                existing = await repo.get_user_by_email(session, email)
                if existing is None:
                    return False
                await self._record_duplicate(
                    session, existing=existing, key=key, request_hash=request_hash
                )
                return True
        except IntegrityError:
            raced = await self._guard.resolve_race(
                key=key, operation=OPERATION, request_hash=request_hash
            )
            return raced is not None
