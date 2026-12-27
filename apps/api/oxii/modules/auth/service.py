from __future__ import annotations

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode, UnauthorizedError
from oxii.core.security import Identity, create_session_token, verify_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth.repository import (
    get_active_user_with_active_tenant,
    get_user_by_email,
)
from oxii.modules.auth.schemas import PublicUser

# Valid Argon2id hash of a throwaway value, used only to keep missing-user
# verification timing closer to a real user check. Never a real credential.
_DUMMY_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "MDEyMzQ1Njc4OWFiY2RlZg$"
    "p5s4a2Q1S0z6T5wZ0G6h3Q8c2vY1nK4u9mR3xJ7bL0c"
)


class AuthService:
    def __init__(
        self, *, settings: Settings, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory

    async def login(self, *, email: str, password: str) -> tuple[str, PublicUser]:
        secret = self._settings.session_secret_value
        if not secret:
            raise AppError(
                ErrorCode.AUTH_NOT_CONFIGURED,
                "Authentication is not configured",
                503,
            )
        normalized_email = email.strip().lower()
        async with self._session_factory() as session:
            user = await get_user_by_email(session, normalized_email)
            if user is None or user.status != "active":
                await asyncio.to_thread(verify_password, password, _DUMMY_HASH)
                raise AppError(
                    ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401
                )
            tenant = await session.get(Tenant, user.tenant_id)
            if tenant is None or tenant.status != "active":
                raise AppError(
                    ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401
                )
            valid = await asyncio.to_thread(verify_password, password, user.password_hash)
            if not valid:
                raise AppError(
                    ErrorCode.INVALID_CREDENTIALS, "Invalid email or password", 401
                )
            token = create_session_token(
                user_id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                role=user.role,
                secret=secret,
                ttl_seconds=self._settings.session_ttl_seconds,
            )
            public_user = PublicUser(
                id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                role=user.role,
            )

        async with self._session_factory() as session, session.begin():
            await create_audit_log(
                session,
                tenant_id=public_user.tenant_id,
                user_id=public_user.id,
                action="auth.login",
                resource_type="user",
                resource_id=str(public_user.id),
            )
        return token, public_user

    async def resolve_identity(self, identity: Identity) -> Identity:
        async with self._session_factory() as session:
            user = await get_active_user_with_active_tenant(
                session, user_id=identity.user_id, tenant_id=identity.tenant_id
            )
            if user is None:
                raise UnauthorizedError("Account is not active or no longer valid")
            return Identity(
                user_id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                role=user.role,
                source=identity.source,
            )

    async def get_public_user(self, identity: Identity) -> PublicUser:
        resolved = await self.resolve_identity(identity)
        return PublicUser(
            id=resolved.user_id,
            tenant_id=resolved.tenant_id,
            email=resolved.email,
            role=resolved.role,
        )

    async def load_user(self, user_id: object) -> User | None:
        from uuid import UUID

        if not isinstance(user_id, UUID) and not isinstance(user_id, str):
            return None
        async with self._session_factory() as session:
            return await session.get(User, user_id)
