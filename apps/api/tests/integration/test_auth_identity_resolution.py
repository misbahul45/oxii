from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from oxii.core.config import Settings
from oxii.core.errors import UnauthorizedError
from oxii.core.security import Identity
from oxii.modules.auth.repository import PLATFORM_SLUG
from oxii.modules.auth.service import AuthService

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_identity_"
PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHQ$" + "0" * 43


@dataclass
class IdentityEnv:
    async_engine: sa.ext.asyncio.AsyncEngine
    factory: async_sessionmaker[AsyncSession]
    engine: sa.Engine
    queries: list[str] = field(default_factory=list)

    def execute(self, sql: str, **params: Any) -> None:
        with self.engine.begin() as connection:
            connection.execute(sa.text(sql), params)

    def service(self) -> AuthService:
        settings = Settings(_env_file=None, cors_origins=["http://localhost:3000"])
        return AuthService(settings=settings, session_factory=self.factory)


@pytest.fixture
def identity_env() -> Iterator[IdentityEnv]:
    import os

    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert direct.host in {"postgres", "localhost", "127.0.0.1"}
    assert direct.database == "oxii"
    schema = f"{SCHEMA_PREFIX}{uuid4().hex}"

    admin = sa.create_engine(direct.set(drivername="postgresql+psycopg"))
    with admin.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

    app_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        poolclass=NullPool,
        connect_args={"server_settings": {"search_path": schema}},
    )
    factory = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    probe = sa.create_engine(
        direct.set(drivername="postgresql+psycopg"),
        connect_args={"options": f"-csearch_path={schema}"},
    )
    env = IdentityEnv(async_engine=app_engine, factory=factory, engine=probe)

    def record_statement(conn: Any, cursor: Any, statement: str, *args: Any, **kwargs: Any) -> None:
        env.queries.append(statement)

    event.listen(app_engine.sync_engine, "before_cursor_execute", record_statement)
    try:
        yield env
    finally:
        event.remove(app_engine.sync_engine, "before_cursor_execute", record_statement)
        probe.dispose()
        asyncio.run(app_engine.dispose())
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


@dataclass(frozen=True)
class Account:
    tenant_id: UUID
    user_id: UUID
    email: str


def _create_tenant(env: IdentityEnv, *, slug: str | None = None, status: str = "active") -> UUID:
    tenant_id = uuid4()
    env.execute(
        "INSERT INTO tenants (id, name, slug, status) VALUES (:id, :name, :slug, :status)",
        id=tenant_id,
        name=f"Tenant {tenant_id.hex[:8]}",
        slug=slug or f"tenant-{uuid4().hex[:16]}",
        status=status,
    )
    return tenant_id


def _create_user(
    env: IdentityEnv,
    *,
    tenant_id: UUID,
    role: str = "owner",
    status: str = "active",
    verified: bool = True,
) -> Account:
    user_id = uuid4()
    email = f"user-{uuid4().hex}@example.test"
    env.execute(
        """
        INSERT INTO users (id, tenant_id, email, password_hash, role, status, email_verified_at)
        VALUES (:id, :tenant_id, :email, :password_hash, :role, :status,
                CASE WHEN :verified THEN now() ELSE NULL END)
        """,
        id=user_id,
        tenant_id=tenant_id,
        email=email,
        password_hash=PASSWORD_HASH,
        role=role,
        status=status,
        verified=verified,
    )
    return Account(tenant_id=tenant_id, user_id=user_id, email=email)


def _create_session(
    env: IdentityEnv,
    *,
    account: Account,
    tenant_id: UUID | None = None,
    expires_at: datetime | None = None,
    revoked: bool = False,
) -> UUID:
    session_id = uuid4()
    created = datetime.now(UTC) - timedelta(minutes=5)
    env.execute(
        """
        INSERT INTO auth_sessions (id, tenant_id, user_id, created_at, expires_at, revoked_at)
        VALUES (:id, :tenant_id, :user_id, :created_at, :expires_at,
                CASE WHEN :revoked THEN :revoked_at ELSE NULL END)
        """,
        id=session_id,
        tenant_id=tenant_id or account.tenant_id,
        user_id=account.user_id,
        created_at=created,
        expires_at=expires_at or created + timedelta(hours=8),
        revoked=revoked,
        revoked_at=created + timedelta(minutes=1),
    )
    return session_id


def _add_membership(
    env: IdentityEnv, *, account: Account, tenant_id: UUID | None = None, role: str, status: str
) -> None:
    env.execute(
        """
        INSERT INTO workspace_memberships (id, tenant_id, user_id, role, status)
        VALUES (:id, :tenant_id, :user_id, :role, :status)
        """,
        id=uuid4(),
        tenant_id=tenant_id or account.tenant_id,
        user_id=account.user_id,
        role=role,
        status=status,
    )


def _identity(account: Account, session_id: UUID, *, role: str = "owner") -> Identity:
    return Identity(
        user_id=account.user_id,
        tenant_id=account.tenant_id,
        email=account.email,
        role=role,
        source="session",
        session_id=session_id,
    )


async def _resolve(env: IdentityEnv, identity: Identity) -> Identity:
    return await env.service().resolve_identity(identity)


@pytest.mark.asyncio
async def test_resolve_identity_happy_path_uses_one_query(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, role="owner")
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account)

    identity_env.queries.clear()
    resolved = await _resolve(identity_env, _identity(account, session_id))

    selects = [q for q in identity_env.queries if q.lstrip().upper().startswith("SELECT")]
    assert len(selects) == 1
    assert resolved.user_id == account.user_id
    assert resolved.tenant_id == tenant_id
    assert resolved.email == account.email
    assert resolved.role == "owner"
    assert resolved.session_id == session_id


@pytest.mark.asyncio
async def test_legacy_owner_without_membership_resolves(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, role="owner")
    session_id = _create_session(identity_env, account=account)

    resolved = await _resolve(identity_env, _identity(account, session_id))
    assert resolved.role == "owner"


@pytest.mark.asyncio
async def test_user_role_without_any_membership_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, role="USER")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id, role="USER"))


@pytest.mark.asyncio
async def test_revoked_session_is_rejected_immediately(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id)
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account, revoked=True)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id))


@pytest.mark.asyncio
async def test_expired_session_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id)
    _add_membership(identity_env, account=account, role="owner", status="active")
    created = datetime.now(UTC) - timedelta(hours=2)
    session_id = _create_session(
        identity_env, account=account, expires_at=created + timedelta(hours=1)
    )

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id))


@pytest.mark.asyncio
async def test_session_claims_must_match_token(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id)
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account)
    other_tenant = _create_tenant(identity_env)

    mismatched = Identity(
        user_id=account.user_id,
        tenant_id=other_tenant,
        email=account.email,
        role="owner",
        source="session",
        session_id=session_id,
    )
    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, mismatched)


@pytest.mark.asyncio
async def test_session_tenant_must_match_user_home_tenant(identity_env: IdentityEnv) -> None:
    home = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=home)
    other = _create_tenant(identity_env)
    session_id = _create_session(identity_env, account=account, tenant_id=other)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id))


@pytest.mark.asyncio
async def test_deactivated_user_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, status="deactivated")
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError) as excinfo:
        await _resolve(identity_env, _identity(account, session_id))
    assert "not active" in str(excinfo.value)


@pytest.mark.asyncio
async def test_inactive_tenant_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env, status="suspended")
    account = _create_user(identity_env, tenant_id=tenant_id)
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id))


@pytest.mark.asyncio
async def test_admin_role_on_customer_tenant_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, role="ADMIN")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id, role="ADMIN"))


@pytest.mark.asyncio
async def test_revoked_membership_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id)
    _add_membership(identity_env, account=account, role="owner", status="revoked")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id))


@pytest.mark.asyncio
async def test_canonical_role_mismatch_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id, role="owner")
    _add_membership(identity_env, account=account, role="owner", status="active")
    session_id = _create_session(identity_env, account=account)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(account, session_id, role="USER"))


@pytest.mark.asyncio
async def test_platform_admin_resolves_only_when_isolated(identity_env: IdentityEnv) -> None:
    platform = _create_tenant(identity_env, slug=PLATFORM_SLUG)
    admin = _create_user(identity_env, tenant_id=platform, role="ADMIN", verified=True)
    session_id = _create_session(identity_env, account=admin)

    resolved = await _resolve(identity_env, _identity(admin, session_id, role="ADMIN"))
    assert resolved.role == "ADMIN"
    assert resolved.tenant_id == platform

    other = _create_user(identity_env, tenant_id=platform, role="member")
    assert other.user_id != admin.user_id
    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(admin, session_id, role="ADMIN"))


@pytest.mark.asyncio
async def test_platform_admin_without_verified_email_is_rejected(identity_env: IdentityEnv) -> None:
    platform = _create_tenant(identity_env, slug=PLATFORM_SLUG)
    admin = _create_user(identity_env, tenant_id=platform, role="ADMIN", verified=False)
    session_id = _create_session(identity_env, account=admin)

    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(admin, session_id, role="ADMIN"))


@pytest.mark.asyncio
async def test_missing_session_id_is_rejected(identity_env: IdentityEnv) -> None:
    tenant_id = _create_tenant(identity_env)
    account = _create_user(identity_env, tenant_id=tenant_id)
    identity = Identity(
        user_id=account.user_id,
        tenant_id=tenant_id,
        email=account.email,
        role="owner",
        source="service",
    )
    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, identity)


@pytest.mark.asyncio
async def test_other_platform_admin_membership_breaks_isolation(identity_env: IdentityEnv) -> None:
    platform = _create_tenant(identity_env, slug=PLATFORM_SLUG)
    admin = _create_user(identity_env, tenant_id=platform, role="ADMIN", verified=True)
    other = _create_user(identity_env, tenant_id=platform, role="ADMIN", verified=True)
    session_id = _create_session(identity_env, account=admin)
    _add_membership(
        identity_env,
        account=other,
        tenant_id=_create_tenant(identity_env),
        role="owner",
        status="active",
    )
    with pytest.raises(UnauthorizedError):
        await _resolve(identity_env, _identity(admin, session_id, role="ADMIN"))
