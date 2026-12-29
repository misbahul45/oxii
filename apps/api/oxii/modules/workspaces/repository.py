from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.foundation.models import Branch, BusinessProfile
from oxii.modules.workspaces.models import WorkspaceMembership, WorkspaceSetting


class WorkspaceRepository:
    async def set_tenant_context(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        await session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )

    async def get_membership(
        self, session: AsyncSession, *, user_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership).where(
                WorkspaceMembership.user_id == user_id,
                WorkspaceMembership.tenant_id == tenant_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_membership_for_update(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership)
            .where(
                WorkspaceMembership.tenant_id == tenant_id,
                WorkspaceMembership.user_id == user_id,
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def has_any_membership(self, session: AsyncSession, user_id: uuid.UUID) -> bool:
        result = await session.scalar(
            select(WorkspaceMembership.id).where(WorkspaceMembership.user_id == user_id).limit(1)
        )
        return result is not None

    async def list_user_memberships(
        self, session: AsyncSession, *, user_id: uuid.UUID, limit: int, offset: int
    ) -> tuple[list[tuple[WorkspaceMembership, Tenant]], int]:
        conditions = (
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.status == "active",
            Tenant.status == "active",
        )
        total = await session.scalar(
            select(func.count(WorkspaceMembership.id))
            .join(Tenant, Tenant.id == WorkspaceMembership.tenant_id)
            .where(*conditions)
        )
        rows = (
            await session.execute(
                select(WorkspaceMembership, Tenant)
                .join(Tenant, Tenant.id == WorkspaceMembership.tenant_id)
                .where(*conditions)
                .order_by(WorkspaceMembership.created_at.asc(), Tenant.id.asc())
                .limit(limit)
                .offset(offset)
            )
        ).all()
        return [(row[0], row[1]) for row in rows], int(total or 0)

    async def create_membership(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role: str,
        status: str = "active",
    ) -> WorkspaceMembership:
        membership = WorkspaceMembership(
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
            status=status,
        )
        session.add(membership)
        await session.flush()
        return membership

    async def update_role(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID, role: str
    ) -> WorkspaceMembership | None:
        membership = await self.get_membership_for_update(
            session, tenant_id=tenant_id, user_id=user_id
        )
        if membership is None:
            return None
        membership.role = role
        await session.flush()
        return membership

    async def list_workspace_members(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, limit: int, offset: int
    ) -> tuple[list[tuple[WorkspaceMembership, User]], int]:
        total = await session.scalar(
            select(func.count(WorkspaceMembership.id)).where(
                WorkspaceMembership.tenant_id == tenant_id
            )
        )
        rows = (
            await session.execute(
                select(WorkspaceMembership, User)
                .join(User, User.id == WorkspaceMembership.user_id)
                .where(WorkspaceMembership.tenant_id == tenant_id)
                .order_by(WorkspaceMembership.created_at.asc(), WorkspaceMembership.id.asc())
                .limit(limit)
                .offset(offset)
            )
        ).all()
        return [(row[0], row[1]) for row in rows], int(total or 0)

    async def get_tenant_by_id(
        self, session: AsyncSession, tenant_id: uuid.UUID, *, for_update: bool = False
    ) -> Tenant | None:
        stmt = select(Tenant).where(Tenant.id == tenant_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_tenant_by_slug(
        self, session: AsyncSession, slug: str, *, for_update: bool = False
    ) -> Tenant | None:
        stmt = select(Tenant).where(Tenant.slug == slug)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_tenant(
        self, session: AsyncSession, *, name: str, slug: str, status: str = "active"
    ) -> Tenant:
        tenant = Tenant(name=name, slug=slug, status=status, version=1)
        session.add(tenant)
        await session.flush()
        return tenant

    async def get_setting_by_tenant_id(
        self, session: AsyncSession, tenant_id: uuid.UUID, *, for_update: bool = False
    ) -> WorkspaceSetting | None:
        stmt = select(WorkspaceSetting).where(WorkspaceSetting.tenant_id == tenant_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_setting(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        timezone: str,
        business_hours: dict[str, Any],
        version: int = 1,
    ) -> WorkspaceSetting:
        setting = WorkspaceSetting(
            tenant_id=tenant_id,
            timezone=timezone,
            business_hours=business_hours,
            version=version,
        )
        session.add(setting)
        await session.flush()
        return setting

    async def get_business_profile(
        self, session: AsyncSession, tenant_id: uuid.UUID
    ) -> BusinessProfile | None:
        result = await session.execute(
            select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def create_business_profile(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        name: str,
        currency: str,
    ) -> BusinessProfile:
        profile = BusinessProfile(tenant_id=tenant_id, name=name, currency=currency)
        session.add(profile)
        await session.flush()
        return profile

    async def list_branches(self, session: AsyncSession, tenant_id: uuid.UUID) -> list[Branch]:
        result = await session.execute(
            select(Branch)
            .where(Branch.tenant_id == tenant_id)
            .order_by(Branch.created_at.asc(), Branch.id.asc())
        )
        return list(result.scalars().all())

    async def get_branch(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        branch_id: uuid.UUID,
        for_update: bool = False,
    ) -> Branch | None:
        stmt = select(Branch).where(Branch.id == branch_id, Branch.tenant_id == tenant_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_branch_by_code(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, code: str
    ) -> Branch | None:
        result = await session.execute(
            select(Branch).where(Branch.tenant_id == tenant_id, Branch.code == code)
        )
        return result.scalar_one_or_none()

    async def create_branch(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, name: str, code: str
    ) -> Branch:
        branch = Branch(tenant_id=tenant_id, name=name, code=code)
        session.add(branch)
        await session.flush()
        return branch

    async def create_session(
        self,
        session: AsyncSession,
        *,
        session_id: uuid.UUID,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        created_at: datetime,
        expires_at: datetime,
    ) -> AuthSession:
        entry = AuthSession(
            id=session_id,
            tenant_id=tenant_id,
            user_id=user_id,
            created_at=created_at,
            expires_at=expires_at,
        )
        session.add(entry)
        await session.flush()
        return entry

    async def get_live_session(
        self, session: AsyncSession, session_id: uuid.UUID
    ) -> AuthSession | None:
        result = await session.execute(
            select(AuthSession).where(
                AuthSession.id == session_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > func.now(),
            )
        )
        return result.scalar_one_or_none()

    async def revoke_session(
        self,
        session: AsyncSession,
        *,
        session_id: uuid.UUID,
        reason: str,
        revoked_at: datetime,
    ) -> bool:
        record = (
            await session.execute(
                select(AuthSession).where(AuthSession.id == session_id).with_for_update()
            )
        ).scalar_one_or_none()
        if record is None or record.revoked_at is not None:
            return False
        record.revoked_at = revoked_at
        record.revoked_reason = reason
        await session.flush()
        return True

    async def revoke_tenant_sessions(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        reason: str,
        revoked_at: datetime,
    ) -> int:
        records = (
            (
                await session.execute(
                    select(AuthSession)
                    .where(AuthSession.tenant_id == tenant_id, AuthSession.revoked_at.is_(None))
                    .with_for_update()
                )
            )
            .scalars()
            .all()
        )
        for record in records:
            record.revoked_at = revoked_at
            record.revoked_reason = reason
        if records:
            await session.flush()
        return len(records)
