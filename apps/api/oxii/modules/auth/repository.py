from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant, User


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_active_user_with_active_tenant(
    session: AsyncSession, *, user_id: uuid.UUID, tenant_id: uuid.UUID | None = None
) -> User | None:
    conditions = [
        User.id == user_id,
        User.status == "active",
        Tenant.status == "active",
    ]
    if tenant_id is not None:
        conditions.append(User.tenant_id == tenant_id)
    stmt = select(User).join(Tenant, Tenant.id == User.tenant_id).where(*conditions)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_tenant_by_id(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
    return result.scalar_one_or_none()


async def get_tenant_by_slug(session: AsyncSession, slug: str) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.slug == slug))
    return result.scalar_one_or_none()
