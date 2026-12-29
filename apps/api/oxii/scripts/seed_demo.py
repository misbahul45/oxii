from __future__ import annotations

import asyncio

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.workspaces.models import WorkspaceMembership


async def ensure_demo_user(
    session: AsyncSession, *, email: str, password_hash: str, tenant_slug: str = "oxii-demo"
) -> None:
    tenant = (
        await session.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    ).scalar_one_or_none()
    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is not None:
        if tenant is None or user.tenant_id != tenant.id:
            raise ValueError("Demo email already belongs to a different tenant")
        membership = (
            await session.execute(
                select(WorkspaceMembership).where(
                    WorkspaceMembership.tenant_id == tenant.id,
                    WorkspaceMembership.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if membership is None:
            session.add(
                WorkspaceMembership(
                    tenant_id=tenant.id,
                    user_id=user.id,
                    role=user.role,
                    status="active",
                )
            )
            await session.flush()
        return
    if tenant is None:
        tenant = Tenant(name="OXII Demo", slug=tenant_slug, status="active")
        session.add(tenant)
        await session.flush()
    user = User(tenant_id=tenant.id, email=email, password_hash=password_hash, role="admin")
    session.add(user)
    await session.flush()
    session.add(
        WorkspaceMembership(
            tenant_id=tenant.id,
            user_id=user.id,
            role=user.role,
            status="active",
        )
    )
    await session.flush()


async def seed() -> None:
    settings = get_settings()
    if settings.app_env is not AppEnv.DEVELOPMENT or make_url(settings.database_url).host not in {
        "postgres",
        "localhost",
        "127.0.0.1",
    }:
        raise RuntimeError("Demo seeding is restricted to a local development database")
    if not settings.demo_password_hash_value.startswith("$argon2"):
        raise RuntimeError("DEMO_PASSWORD_HASH must be a configured Argon2 hash")
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine)() as session, session.begin():
            await ensure_demo_user(
                session, email=settings.demo_email, password_hash=settings.demo_password_hash_value
            )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
