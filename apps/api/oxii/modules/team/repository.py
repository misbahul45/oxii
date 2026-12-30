from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.models import AuditLog
from oxii.modules.auth.models import AuthSession
from oxii.modules.jobs.models import Job, JobEvent
from oxii.modules.team.models import TeamInvitation, TeamRolePermission
from oxii.modules.team.rbac import resolve_effective_permissions
from oxii.modules.workspaces.models import WorkspaceMembership

ACTIVE_JOB_STATUSES: tuple[str, ...] = (
    "queued",
    "dispatching",
    "running",
    "awaiting_approval",
    "retrying",
)


class TeamRepository:
    async def set_tenant_context(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        await session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )

    async def lock_tenant(self, session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
        result = await session.execute(
            select(Tenant).where(Tenant.id == tenant_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def lock_user(self, session: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await session.execute(select(User).where(User.id == user_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_user_by_id(self, session: AsyncSession, user_id: uuid.UUID) -> User | None:
        return await session.get(User, user_id)

    async def get_membership(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership).where(
                WorkspaceMembership.tenant_id == tenant_id,
                WorkspaceMembership.user_id == user_id,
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

    async def get_membership_by_id(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, member_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership).where(
                WorkspaceMembership.id == member_id,
                WorkspaceMembership.tenant_id == tenant_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_membership_by_id_for_update(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, member_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership)
            .where(
                WorkspaceMembership.id == member_id,
                WorkspaceMembership.tenant_id == tenant_id,
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_active_membership_by_email(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, email: str
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership)
            .join(User, User.id == WorkspaceMembership.user_id)
            .where(
                WorkspaceMembership.tenant_id == tenant_id,
                WorkspaceMembership.status == "active",
                func.lower(User.email) == email,
            )
        )
        return result.scalar_one_or_none()

    async def count_active_owners(self, session: AsyncSession, tenant_id: uuid.UUID) -> int:
        count = await session.scalar(
            select(func.count(WorkspaceMembership.id)).where(
                WorkspaceMembership.tenant_id == tenant_id,
                WorkspaceMembership.status == "active",
                WorkspaceMembership.role == "owner",
            )
        )
        return int(count or 0)

    async def create_invitation(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        email: str,
        role: str,
        permissions: list[str],
        token_hash: str,
        invited_by_user_id: uuid.UUID,
        expires_at: datetime,
    ) -> TeamInvitation:
        invitation = TeamInvitation(
            tenant_id=tenant_id,
            email=email,
            role=role,
            permissions=permissions,
            token_hash=token_hash,
            status="pending",
            invited_by_user_id=invited_by_user_id,
            expires_at=expires_at,
        )
        session.add(invitation)
        await session.flush()
        return invitation

    async def get_invitation_by_id_for_update(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, invitation_id: uuid.UUID
    ) -> TeamInvitation | None:
        result = await session.execute(
            select(TeamInvitation)
            .where(
                TeamInvitation.id == invitation_id,
                TeamInvitation.tenant_id == tenant_id,
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_invitation_tenant_id_by_token_hash(
        self, session: AsyncSession, *, token_hash: str
    ) -> uuid.UUID | None:
        result = await session.execute(
            select(TeamInvitation.tenant_id).where(TeamInvitation.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def expire_overdue_invitations(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, now: datetime
    ) -> int:
        result = await session.execute(
            update(TeamInvitation)
            .where(
                TeamInvitation.tenant_id == tenant_id,
                TeamInvitation.status == "pending",
                TeamInvitation.expires_at <= now,
            )
            .values(
                status="expired",
                version=TeamInvitation.version + 1,
                updated_at=now,
            )
        )
        await session.flush()
        rowcount = getattr(result, "rowcount", 0)
        return int(rowcount or 0)

    async def get_invitation_by_token_hash_for_update(
        self, session: AsyncSession, *, token_hash: str
    ) -> TeamInvitation | None:
        result = await session.execute(
            select(TeamInvitation).where(TeamInvitation.token_hash == token_hash).with_for_update()
        )
        return result.scalar_one_or_none()

    async def list_invitations(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        status: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[TeamInvitation], int]:
        conditions = [TeamInvitation.tenant_id == tenant_id]
        if status is not None:
            conditions.append(TeamInvitation.status == status)
        total = await session.scalar(select(func.count(TeamInvitation.id)).where(*conditions))
        rows = (
            (
                await session.execute(
                    select(TeamInvitation)
                    .where(*conditions)
                    .order_by(TeamInvitation.created_at.desc(), TeamInvitation.id.desc())
                    .limit(limit)
                    .offset(offset)
                )
            )
            .scalars()
            .all()
        )
        return list(rows), int(total or 0)

    async def list_members_with_job_counts(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[WorkspaceMembership, User, int]], int]:
        total = await session.scalar(
            select(func.count(WorkspaceMembership.id)).where(
                WorkspaceMembership.tenant_id == tenant_id
            )
        )
        active_jobs_subq = (
            select(
                Job.user_id.label("user_id"),
                func.count(Job.id).label("active_jobs_count"),
            )
            .where(
                Job.tenant_id == tenant_id,
                Job.status.in_(ACTIVE_JOB_STATUSES),
            )
            .group_by(Job.user_id)
            .subquery()
        )
        rows = (
            await session.execute(
                select(
                    WorkspaceMembership,
                    User,
                    func.coalesce(active_jobs_subq.c.active_jobs_count, 0),
                )
                .join(User, User.id == WorkspaceMembership.user_id)
                .outerjoin(active_jobs_subq, active_jobs_subq.c.user_id == User.id)
                .where(WorkspaceMembership.tenant_id == tenant_id)
                .order_by(WorkspaceMembership.created_at.asc(), WorkspaceMembership.id.asc())
                .limit(limit)
                .offset(offset)
            )
        ).all()
        return [(row[0], row[1], int(row[2])) for row in rows], int(total or 0)

    async def list_active_jobs_for_update(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> list[Job]:
        result = await session.execute(
            select(Job)
            .where(
                Job.tenant_id == tenant_id,
                Job.user_id == user_id,
                Job.status.in_(ACTIVE_JOB_STATUSES),
            )
            .order_by(Job.created_at.asc(), Job.id.asc())
            .with_for_update()
        )
        return list(result.scalars().all())

    async def append_job_event(
        self,
        session: AsyncSession,
        *,
        job_id: uuid.UUID,
        tenant_id: uuid.UUID,
        event_type: str,
        message: str,
        payload: dict[str, str],
    ) -> JobEvent:
        event = JobEvent(
            job_id=job_id,
            tenant_id=tenant_id,
            event_type=event_type,
            message=message,
            payload=payload,
        )
        session.add(event)
        await session.flush()
        return event

    async def revoke_member_sessions(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        reason: str,
        revoked_at: datetime,
    ) -> int:
        records = (
            (
                await session.execute(
                    select(AuthSession)
                    .where(
                        AuthSession.tenant_id == tenant_id,
                        AuthSession.user_id == user_id,
                        AuthSession.revoked_at.is_(None),
                    )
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

    async def list_permission_overrides(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, role: str | None = None
    ) -> list[TeamRolePermission]:
        conditions = [TeamRolePermission.tenant_id == tenant_id]
        if role is not None:
            conditions.append(TeamRolePermission.role == role)
        result = await session.execute(
            select(TeamRolePermission)
            .where(*conditions)
            .order_by(TeamRolePermission.role.asc(), TeamRolePermission.permission.asc())
        )
        return list(result.scalars().all())

    async def effective_permissions(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, role: str
    ) -> frozenset[str]:
        if role == "owner":
            return resolve_effective_permissions(role)
        rows = await self.list_permission_overrides(session, tenant_id=tenant_id, role=role)
        overrides = {row.permission: row.granted for row in rows}
        return resolve_effective_permissions(role, overrides)

    async def upsert_permission_override(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        role: str,
        permission: str,
        granted: bool,
        updated_by_user_id: uuid.UUID,
    ) -> TeamRolePermission:
        statement = (
            pg_insert(TeamRolePermission)
            .values(
                tenant_id=tenant_id,
                role=role,
                permission=permission,
                granted=granted,
                updated_by_user_id=updated_by_user_id,
                version=1,
            )
            .on_conflict_do_update(
                index_elements=["tenant_id", "role", "permission"],
                set_={
                    "granted": granted,
                    "updated_by_user_id": updated_by_user_id,
                    "version": TeamRolePermission.version + 1,
                    "updated_at": func.now(),
                },
            )
            .returning(TeamRolePermission)
        )
        result = await session.execute(statement)
        entry = result.scalar_one()
        await session.flush()
        return entry

    async def list_team_activity(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[AuditLog], int]:
        conditions = (
            AuditLog.tenant_id == tenant_id,
            AuditLog.action.like("team.%"),
        )
        total = await session.scalar(select(func.count(AuditLog.id)).where(*conditions))
        rows = (
            (
                await session.execute(
                    select(AuditLog)
                    .where(*conditions)
                    .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                    .limit(limit)
                    .offset(offset)
                )
            )
            .scalars()
            .all()
        )
        return list(rows), int(total or 0)
