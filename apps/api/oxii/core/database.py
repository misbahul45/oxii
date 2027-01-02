"""Async SQLAlchemy engine and session management.

Runtime API requests share a bounded pool per application lifespan.
Standalone scripts and short-lived engines retain NullPool.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from oxii.core.config import Settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def create_engine(settings: Settings, *, pooled: bool = False) -> AsyncEngine:
    return create_async_engine(
        settings.database_url,
        **(
            {"pool_size": 4, "max_overflow": 4, "pool_recycle": 240, "pool_timeout": 5}
            if pooled
            else {"poolclass": NullPool}
        ),
        pool_pre_ping=True,
        connect_args={"timeout": 10, "server_settings": {"application_name": "oxii-api"}},
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def sync_sqlalchemy_url(direct_url: str) -> str:
    """Convert the plain psycopg URL to a SQLAlchemy sync psycopg URL for Alembic."""
    return direct_url.replace("postgresql://", "postgresql+psycopg://", 1)


def import_models() -> None:
    """Import model modules so SQLAlchemy metadata is complete."""
    from oxii.modules.accounts import models as accounts
    from oxii.modules.administration import models as administration
    from oxii.modules.approval import models as approval
    from oxii.modules.audit import models as audit
    from oxii.modules.auth import models as auth
    from oxii.modules.automation_policy import models as automation_policy
    from oxii.modules.billing import models as billing
    from oxii.modules.foundation import models as foundation
    from oxii.modules.jobs import models as jobs
    from oxii.modules.notification_governance import models as notifications
    from oxii.modules.settings_security import models as settings_security
    from oxii.modules.support import models as support
    from oxii.modules.team import models as team
    from oxii.modules.workspace import models as workspace
    from oxii.modules.workspaces import models as workspaces

    _ = (
        accounts,
        administration,
        approval,
        audit,
        auth,
        automation_policy,
        billing,
        foundation,
        jobs,
        notifications,
        settings_security,
        support,
        team,
        workspace,
        workspaces,
    )


async def session_scope(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as session, session.begin():
        yield session


@asynccontextmanager
async def tenant_session_scope(
    session_factory: async_sessionmaker[AsyncSession],
    tenant_id: uuid.UUID,
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as session, session.begin():
        await session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )
        yield session
