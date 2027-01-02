from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import (
    AccountOwnershipConflictError,
    AppError,
    ErrorCode,
    ForbiddenError,
    SessionUnavailableError,
    UnauthorizedError,
)
from oxii.core.security import Identity, create_session_token, verify_password
from oxii.modules.accounts.models import User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth import repository as repo
from oxii.modules.auth.idempotency import IdempotencyGuard, normalize_key
from oxii.modules.auth.schemas import PublicUser
from oxii.modules.auth.tokens import fingerprint
from oxii.modules.workspaces.models import WorkspaceMembership

_DUMMY_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "MDEyMzQ1Njc4OWFiY2RlZg$"
    "p5s4a2Q1S0z6T5wZ0G6h3Q8c2vY1nK4u9mR3xJ7bL0c"
)

REVOKE_OPERATION = "session_revoke"
DEACTIVATE_OPERATION = "account_deactivate"


@dataclass(frozen=True, slots=True)
class SessionGrant:
    token: str
    session_id: uuid.UUID
    user: PublicUser


class AuthService:
    def __init__(
        self, *, settings: Settings, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory

    def _secret(self) -> str:
        secret = self._settings.session_secret_value
        if not secret:
            raise AppError(
                ErrorCode.AUTH_NOT_CONFIGURED,
                "Authentication is not configured",
                503,
            )
        return secret

    def _guard(self) -> IdempotencyGuard:
        return IdempotencyGuard(
            session_factory=self._session_factory,
            ttl_seconds=self._settings.auth_idempotency_ttl_seconds,
        )

    async def login(self, *, email: str, password: str) -> SessionGrant:
        secret = self._secret()
        normalized_email = email.strip().lower()
        session_id = uuid.uuid4()
        now = datetime.now(UTC)
        expires_at = now + timedelta(seconds=self._settings.session_ttl_seconds)

        async with self._session_factory() as session, session.begin():
            user = await repo.get_user_by_email(session, normalized_email)
            if user is None or user.status != "active":
                await asyncio.to_thread(verify_password, password, _DUMMY_HASH)
                raise AppError(ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401)
            valid = await asyncio.to_thread(verify_password, password, user.password_hash)
            if not valid:
                raise AppError(ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401)

            target_role = await self._session_role(session, user)
            if target_role is None:
                raise AppError(ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401)
            target_tenant_id = user.tenant_id

            await repo.create_session(
                session,
                session_id=session_id,
                tenant_id=target_tenant_id,
                user_id=user.id,
                expires_at=expires_at,
            )
            token = create_session_token(
                user_id=user.id,
                tenant_id=target_tenant_id,
                email=user.email,
                role=target_role,
                secret=secret,
                ttl_seconds=self._settings.session_ttl_seconds,
                session_id=session_id,
            )
            public_user = PublicUser(
                id=user.id,
                tenant_id=target_tenant_id,
                email=user.email,
                role=target_role,
            )
            await create_audit_log(
                session,
                tenant_id=target_tenant_id,
                user_id=user.id,
                action="auth.login",
                resource_type="user",
                resource_id=str(user.id),
                details={"session_id": str(session_id)},
            )

        return SessionGrant(token=token, session_id=session_id, user=public_user)

    @staticmethod
    def _decide_role(
        *,
        tenant_slug: str,
        tenant_status: str,
        user_role: str,
        email_verified_at: datetime | None,
        platform_isolated: bool,
        membership_role: str | None,
        membership_status: str | None,
        has_any_membership: bool,
    ) -> str | None:
        if tenant_status != "active":
            return None
        if tenant_slug == repo.PLATFORM_SLUG:
            if user_role == "ADMIN" and email_verified_at is not None and platform_isolated:
                return user_role
            return None
        if user_role.strip() == "ADMIN":
            return None
        if membership_role is None:
            if user_role == "USER":
                return None
            return None if has_any_membership else user_role
        if membership_status != "active" or membership_role.strip() == "ADMIN":
            return None
        if "USER" in {membership_role, user_role} and membership_role != user_role:
            return None
        return membership_role

    async def _session_role(self, session: AsyncSession, user: User) -> str | None:
        tenant = await repo.get_tenant_by_id(session, user.tenant_id)
        if tenant is None or tenant.status != "active":
            return None
        platform_isolated = False
        if (
            tenant.slug == repo.PLATFORM_SLUG
            and user.role == "ADMIN"
            and user.email_verified_at is not None
        ):
            platform_isolated = await repo.platform_is_isolated(session, tenant.id)
        membership: WorkspaceMembership | None = None
        has_any_membership = False
        if tenant.slug != repo.PLATFORM_SLUG and user.role.strip() != "ADMIN":
            membership = await repo.get_membership(session, user_id=user.id, tenant_id=tenant.id)
            if membership is None and user.role != "USER":
                has_any_membership = await repo.has_any_membership(session, user.id)
        return self._decide_role(
            tenant_slug=tenant.slug,
            tenant_status=tenant.status,
            user_role=user.role,
            email_verified_at=user.email_verified_at,
            platform_isolated=platform_isolated,
            membership_role=membership.role if membership is not None else None,
            membership_status=membership.status if membership is not None else None,
            has_any_membership=has_any_membership,
        )

    async def resolve_identity(self, identity: Identity) -> Identity:
        if identity.session_id is None:
            raise UnauthorizedError("Session is no longer valid")
        async with self._session_factory() as session:
            live = await repo.get_live_identity(session, identity.session_id)
            if (
                live is None
                or live.session_user_id != identity.user_id
                or live.session_tenant_id != identity.tenant_id
            ):
                raise UnauthorizedError("Session is no longer valid")
            if live.user_status != "active":
                raise UnauthorizedError("Account is not active or no longer valid")
            role = self._decide_role(
                tenant_slug=live.tenant_slug,
                tenant_status=live.tenant_status,
                user_role=live.user_role,
                email_verified_at=live.email_verified_at,
                platform_isolated=live.platform_isolated,
                membership_role=live.membership_role,
                membership_status=live.membership_status,
                has_any_membership=live.has_any_membership,
            )
            canonical = bool({"ADMIN", "USER"} & {identity.role, live.user_role})
            if (
                live.user_tenant_id != live.session_tenant_id
                or role is None
                or (canonical and identity.role != role)
            ):
                raise UnauthorizedError("Session is no longer valid")
            return Identity(
                user_id=live.user_id,
                tenant_id=live.session_tenant_id,
                email=live.email,
                role=role,
                source=identity.source,
                session_id=identity.session_id,
            )

    async def get_public_user(self, identity: Identity) -> PublicUser:
        resolved = await self.resolve_identity(identity)
        return PublicUser(
            id=resolved.user_id,
            tenant_id=resolved.tenant_id,
            email=resolved.email,
            role=resolved.role,
        )

    async def logout(self, identity: Identity) -> bool:
        if identity.session_id is None:
            raise UnauthorizedError("Session is no longer valid")
        now = datetime.now(UTC)
        async with self._session_factory() as session, session.begin():
            revoked = await repo.revoke_session(
                session,
                session_id=identity.session_id,
                reason="logout",
                revoked_at=now,
            )
            if not revoked:
                raise SessionUnavailableError()
            await create_audit_log(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                action="auth.logout",
                resource_type="auth_session",
                resource_id=str(identity.session_id),
            )
        return True

    async def revoke_session(
        self, *, identity: Identity, session_id: uuid.UUID, idempotency_key: str
    ) -> uuid.UUID:
        key = normalize_key(idempotency_key)
        request_hash = fingerprint("session_revoke", str(identity.user_id), str(session_id))
        guard = self._guard()
        replay = await guard.replay(key=key, operation=REVOKE_OPERATION, request_hash=request_hash)
        if replay is not None:
            return session_id

        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                record = await repo.get_session_record(session, session_id, for_update=True)
                if record is None or record.user_id != identity.user_id:
                    raise ForbiddenError("You can only revoke your own sessions")
                if record.revoked_at is not None or record.expires_at <= now:
                    raise SessionUnavailableError()
                record.revoked_at = now
                record.revoked_reason = "revoked_by_owner"
                await create_audit_log(
                    session,
                    tenant_id=identity.tenant_id,
                    user_id=identity.user_id,
                    action="auth.session_revoked",
                    resource_type="auth_session",
                    resource_id=str(session_id),
                )
                await guard.record(
                    session,
                    key=key,
                    operation=REVOKE_OPERATION,
                    request_hash=request_hash,
                    outcome="session_revoked",
                    user_id=identity.user_id,
                    tenant_id=identity.tenant_id,
                )
        except IntegrityError:
            raced = await guard.resolve_race(
                key=key, operation=REVOKE_OPERATION, request_hash=request_hash
            )
            if raced is None:
                raise
        return session_id

    async def deactivate_account(self, *, identity: Identity, idempotency_key: str) -> int:
        key = normalize_key(idempotency_key)
        request_hash = fingerprint("account_deactivate", str(identity.user_id))
        guard = self._guard()
        replay = await guard.replay(
            key=key, operation=DEACTIVATE_OPERATION, request_hash=request_hash
        )
        retention_days = self._settings.auth_deactivation_retention_days
        if replay is not None:
            return retention_days

        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                user_snapshot = await session.get(User, identity.user_id)
                if user_snapshot is None or user_snapshot.status != "active":
                    raise UnauthorizedError("Account is not active or no longer valid")
                candidate_ids = await repo.list_active_owner_tenant_ids(session, user_snapshot)
                locked_tenant_ids: set[uuid.UUID] = set()
                for tenant_id in sorted(candidate_ids, key=str):
                    await repo.lock_tenant_by_id(session, tenant_id)
                    locked_tenant_ids.add(tenant_id)
                user = await repo.lock_user(session, identity.user_id)
                if user is None or user.status != "active":
                    raise UnauthorizedError("Account is not active or no longer valid")
                owner_tenant_ids = await repo.list_active_owner_tenant_ids(session, user)
                for owner_tenant_id in sorted(owner_tenant_ids, key=str):
                    if owner_tenant_id not in locked_tenant_ids:
                        await repo.lock_tenant_by_id(session, owner_tenant_id)
                        locked_tenant_ids.add(owner_tenant_id)
                    owners = await repo.count_active_owners(session, owner_tenant_id)
                    if owners <= 1:
                        raise AccountOwnershipConflictError()
                user.status = "deactivated"
                await repo.revoke_user_sessions(
                    session,
                    user_id=user.id,
                    reason="account_deactivated",
                    revoked_at=now,
                )
                await repo.revoke_open_tokens(
                    session,
                    user_id=user.id,
                    purpose="verify",
                    revoked_at=now,
                )
                await repo.revoke_open_tokens(
                    session,
                    user_id=user.id,
                    purpose="reset",
                    revoked_at=now,
                )
                await create_audit_log(
                    session,
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    action="auth.account_deactivated",
                    resource_type="user",
                    resource_id=str(user.id),
                    details={"retention_days": retention_days},
                )
                await guard.record(
                    session,
                    key=key,
                    operation=DEACTIVATE_OPERATION,
                    request_hash=request_hash,
                    outcome="account_deactivated",
                    user_id=user.id,
                    tenant_id=user.tenant_id,
                )
        except IntegrityError:
            raced = await guard.resolve_race(
                key=key, operation=DEACTIVATE_OPERATION, request_hash=request_hash
            )
            if raced is None:
                raise
        return retention_days

    async def load_user(self, user_id: object) -> User | None:
        if not isinstance(user_id, uuid.UUID) and not isinstance(user_id, str):
            return None
        async with self._session_factory() as session:
            return await session.get(User, user_id)


__all__ = ["AuthService", "SessionGrant"]
