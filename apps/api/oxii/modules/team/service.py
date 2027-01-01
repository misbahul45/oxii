from __future__ import annotations

import uuid

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import ForbiddenError, WorkspaceUnavailableError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant
from oxii.modules.audit.models import AuditLog
from oxii.modules.team.ports import TeamPermissionPort
from oxii.modules.team.repository import TeamRepository
from oxii.modules.team.schemas import (
    TeamActivityItem,
    TeamActivityListData,
    TeamInvitationDecisionData,
    TeamInvitationListData,
    TeamInvitationRevokeRequest,
    TeamInvitationTokenRequest,
    TeamInviteData,
    TeamInviteRequest,
    TeamMemberListData,
    TeamMemberRemoveData,
    TeamMemberRemoveRequest,
    TeamPermissionsData,
    TeamPermissionUpdateRequest,
    TeamRoleUpdateData,
    TeamRoleUpdateRequest,
)
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership

RETIRED_TEAM_MESSAGE = (
    "Team collaboration, invitations, and role transfers are retired in single-business mode"
)
ACTIVITY_FORBIDDEN_MESSAGE = "Business ownership is quarantined or unavailable for this account"


class TeamService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        repo: TeamRepository | None = None,
        permissions: TeamPermissionPort | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._repo = repo or TeamRepository()
        self._permissions = permissions
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    def _raise_retired(self) -> WorkspaceUnavailableError:
        return WorkspaceUnavailableError(RETIRED_TEAM_MESSAGE, status_code=410)

    async def invite_member(
        self,
        *,
        identity: Identity,
        body: TeamInviteRequest,
        idempotency_key: str,
    ) -> TeamInviteData:
        raise self._raise_retired()

    async def list_invitations(
        self,
        *,
        identity: Identity,
        status: str | None,
        limit: int,
        offset: int,
    ) -> TeamInvitationListData:
        raise self._raise_retired()

    async def revoke_invitation(
        self,
        *,
        identity: Identity,
        invitation_id: uuid.UUID,
        body: TeamInvitationRevokeRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        raise self._raise_retired()

    async def accept_invitation(
        self,
        *,
        identity: Identity,
        body: TeamInvitationTokenRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        raise self._raise_retired()

    async def reject_invitation(
        self,
        *,
        identity: Identity,
        body: TeamInvitationTokenRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        raise self._raise_retired()

    async def list_members(
        self,
        *,
        identity: Identity,
        limit: int,
        offset: int,
    ) -> TeamMemberListData:
        raise self._raise_retired()

    async def update_member_role(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamRoleUpdateRequest,
        idempotency_key: str,
    ) -> TeamRoleUpdateData:
        raise self._raise_retired()

    async def remove_member(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamMemberRemoveRequest,
        idempotency_key: str,
    ) -> TeamMemberRemoveData:
        raise self._raise_retired()

    async def get_permissions(self, *, identity: Identity) -> TeamPermissionsData:
        raise self._raise_retired()

    async def update_permission(
        self,
        *,
        identity: Identity,
        body: TeamPermissionUpdateRequest,
        idempotency_key: str,
    ) -> TeamPermissionsData:
        raise self._raise_retired()

    async def list_activity(
        self,
        *,
        identity: Identity,
        limit: int,
        offset: int,
    ) -> TeamActivityListData:
        if identity.role.strip() == "ADMIN":
            raise ForbiddenError(ACTIVITY_FORBIDDEN_MESSAGE)
        bounded_limit = max(1, min(limit, 100))
        bounded_offset = max(0, offset)
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=False
            )
            if classified.status != "verified" or not classified.candidate_tenant_ids:
                raise ForbiddenError(ACTIVITY_FORBIDDEN_MESSAGE)
            target_tenant_id = (
                classified.ownership.tenant_id
                if classified.ownership is not None
                else uuid.UUID(classified.candidate_tenant_ids[0])
            )
            if target_tenant_id != identity.tenant_id:
                raise ForbiddenError(ACTIVITY_FORBIDDEN_MESSAGE)
            tenant = await session.get(Tenant, target_tenant_id)
            if tenant is None or tenant.status != "active":
                raise ForbiddenError(ACTIVITY_FORBIDDEN_MESSAGE)
            await self._ownership.set_tenant_context(session, target_tenant_id)
            membership = (
                await session.execute(
                    select(WorkspaceMembership).where(
                        WorkspaceMembership.tenant_id == target_tenant_id,
                        WorkspaceMembership.user_id == identity.user_id,
                    )
                )
            ).scalar_one_or_none()
            if membership is not None and membership.status != "active":
                raise ForbiddenError(ACTIVITY_FORBIDDEN_MESSAGE)
            total = await session.scalar(
                select(func.count(AuditLog.id)).where(
                    AuditLog.tenant_id == target_tenant_id,
                    AuditLog.action.like("team.%"),
                )
            )
            rows = list(
                (
                    await session.execute(
                        select(AuditLog)
                        .where(
                            AuditLog.tenant_id == target_tenant_id,
                            AuditLog.action.like("team.%"),
                        )
                        .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
                        .limit(bounded_limit)
                        .offset(bounded_offset)
                    )
                )
                .scalars()
                .all()
            )
        return TeamActivityListData(
            items=[
                TeamActivityItem(
                    id=row.id,
                    action=row.action,
                    resource_type=row.resource_type,
                    resource_id=row.resource_id,
                    actor_user_id=row.user_id,
                    details=dict(row.details) if isinstance(row.details, dict) else None,
                    created_at=row.created_at,
                )
                for row in rows
            ],
            total=int(total or 0),
            limit=bounded_limit,
            offset=bounded_offset,
        )
