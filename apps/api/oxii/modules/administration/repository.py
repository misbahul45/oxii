from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant, User
from oxii.modules.administration.models import AdministrativeAction, SupportGrant
from oxii.modules.auth.models import AuthSession


async def get_grant_locked(session: AsyncSession, *, grant_id: uuid.UUID) -> SupportGrant | None:
    result = await session.execute(
        select(SupportGrant).where(SupportGrant.id == grant_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def get_grant_by_request_id(
    session: AsyncSession, *, request_id: uuid.UUID
) -> SupportGrant | None:
    result = await session.execute(
        select(SupportGrant).where(SupportGrant.request_id == request_id)
    )
    return result.scalar_one_or_none()


async def create_grant(session: AsyncSession, grant: SupportGrant) -> SupportGrant:
    session.add(grant)
    await session.flush()
    return grant


async def list_grants(
    session: AsyncSession,
    *,
    status: str | None = None,
    actor_id: uuid.UUID | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[SupportGrant]:
    query = select(SupportGrant)
    if status is not None:
        query = query.where(SupportGrant.status == status)
    if actor_id is not None:
        query = query.where(SupportGrant.support_actor_id == actor_id)
    result = await session.execute(
        query.order_by(SupportGrant.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def count_grants(
    session: AsyncSession, *, status: str | None = None, actor_id: uuid.UUID | None = None
) -> int:
    query = select(func.count()).select_from(SupportGrant)
    if status is not None:
        query = query.where(SupportGrant.status == status)
    if actor_id is not None:
        query = query.where(SupportGrant.support_actor_id == actor_id)
    return int((await session.execute(query)).scalar_one())


async def list_active_grants_for_actor(
    session: AsyncSession, *, actor_id: uuid.UUID, now: datetime
) -> list[SupportGrant]:
    result = await session.execute(
        select(SupportGrant).where(
            SupportGrant.support_actor_id == actor_id,
            SupportGrant.status == "granted",
            SupportGrant.revoked_at.is_(None),
            SupportGrant.expires_at.is_not(None),
            SupportGrant.expires_at > now,
        )
    )
    return list(result.scalars().all())


async def create_administrative_action(
    session: AsyncSession, action: AdministrativeAction
) -> AdministrativeAction:
    session.add(action)
    await session.flush()
    return action


async def list_administrative_actions(
    session: AsyncSession,
    *,
    action_prefix: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AdministrativeAction]:
    query = select(AdministrativeAction)
    if action_prefix is not None:
        query = query.where(AdministrativeAction.action.like(f"{action_prefix}%"))
    result = await session.execute(
        query.order_by(AdministrativeAction.occurred_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def count_administrative_actions(
    session: AsyncSession, *, action_prefix: str | None = None
) -> int:
    query = select(func.count()).select_from(AdministrativeAction)
    if action_prefix is not None:
        query = query.where(AdministrativeAction.action.like(f"{action_prefix}%"))
    return int((await session.execute(query)).scalar_one())


async def get_user_locked(session: AsyncSession, *, user_id: uuid.UUID) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id).with_for_update())
    return result.scalar_one_or_none()


async def list_accounts(
    session: AsyncSession, *, limit: int = 100, offset: int = 0
) -> list[tuple[User, str]]:
    result = await session.execute(
        select(User, Tenant.slug)
        .join(Tenant, Tenant.id == User.tenant_id)
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return [(row[0], row[1]) for row in result.all()]


async def count_accounts(session: AsyncSession) -> int:
    return int((await session.execute(select(func.count()).select_from(User))).scalar_one())


async def count_live_sessions(session: AsyncSession, *, user_id: uuid.UUID, now: datetime) -> int:
    return int(
        (
            await session.execute(
                select(func.count())
                .select_from(AuthSession)
                .where(
                    AuthSession.user_id == user_id,
                    AuthSession.revoked_at.is_(None),
                    AuthSession.expires_at > now,
                )
            )
        ).scalar_one()
    )


async def get_tenant(session: AsyncSession, *, tenant_id: uuid.UUID) -> Tenant | None:
    return await session.get(Tenant, tenant_id)


async def get_user(session: AsyncSession, *, user_id: uuid.UUID) -> User | None:
    return await session.get(User, user_id)


def owner_approval_granted(grant: SupportGrant) -> bool:
    approval: dict[str, Any] | None = grant.owner_approval
    if not isinstance(approval, dict):
        return False
    return approval.get("approved") is True and approval.get("by_user_id") == str(
        grant.subject_user_id
    )
