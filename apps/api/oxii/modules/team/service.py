from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import TypeGuard, TypeVar

from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import AppEnv, Settings
from oxii.core.errors import (
    AccountOwnershipConflictError,
    ActiveWorkUnassignedError,
    AppError,
    ErrorCode,
    ForbiddenError,
    InvitationConflictError,
    InvitationUnavailableError,
    MemberAlreadyExistsError,
    NotFoundError,
    VersionConflictError,
    WorkspaceUnavailableError,
)
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.team.idempotency import (
    TeamIdempotencyGuard,
    normalize_key,
    request_fingerprint,
)
from oxii.modules.team.models import TeamInvitation
from oxii.modules.team.ports import TeamPermissionPort
from oxii.modules.team.rbac import (
    ALL_ROLES,
    BUILTIN_ROLE_PERMS,
    resolve_effective_permissions,
)
from oxii.modules.team.repository import TeamRepository
from oxii.modules.team.schemas import (
    TeamActivityItem,
    TeamActivityListData,
    TeamInvitationDecisionData,
    TeamInvitationListData,
    TeamInvitationRevokeRequest,
    TeamInvitationSummary,
    TeamInvitationTokenRequest,
    TeamInviteData,
    TeamInviteRequest,
    TeamMemberListData,
    TeamMemberRemoveData,
    TeamMemberRemoveRequest,
    TeamMemberSummary,
    TeamPermissionOverrideSummary,
    TeamPermissionsData,
    TeamPermissionUpdateRequest,
    TeamRoleUpdateData,
    TeamRoleUpdateRequest,
)
from oxii.modules.team.tokens import generate_invite_token, hash_invite_token
from oxii.modules.workspaces.models import WorkspaceMembership

INVITE_OPERATION = "team_invite"
REVOKE_OPERATION = "team_invitation_revoke"
ACCEPT_OPERATION = "team_invitation_accept"
REJECT_OPERATION = "team_invitation_reject"
ROLE_UPDATE_OPERATION = "team_member_role_update"
REMOVE_OPERATION = "team_member_remove"
PERMISSION_UPDATE_OPERATION = "team_permission_update"
PRIVILEGED_ROLES: frozenset[str] = frozenset({"owner", "admin"})

ModelT = TypeVar("ModelT", bound=BaseModel)


def _to_invitation_summary(invitation: TeamInvitation) -> TeamInvitationSummary:
    return TeamInvitationSummary(
        id=invitation.id,
        tenant_id=invitation.tenant_id,
        email=invitation.email,
        role=invitation.role,
        permissions=list(invitation.permissions or []),
        status=invitation.status,
        version=invitation.version,
        invited_by_user_id=invitation.invited_by_user_id,
        expires_at=invitation.expires_at,
        accepted_at=invitation.accepted_at,
        revoked_at=invitation.revoked_at,
        created_at=invitation.created_at,
    )


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    if expires_at.tzinfo is None:
        return expires_at.replace(tzinfo=UTC) <= now
    return expires_at <= now


def _is_pending_unique_violation(exc: IntegrityError) -> bool:
    return "uq_team_invitations_pending_tenant_email" in str(exc.orig)


def _is_active_membership(
    membership: WorkspaceMembership | None,
) -> TypeGuard[WorkspaceMembership]:
    return membership is not None and membership.status == "active"


def _is_active_user(user: User | None) -> TypeGuard[User]:
    return user is not None and user.status == "active"


def _assert_can_manage_target(caller_role: str, target_role: str, message: str) -> None:
    if target_role in PRIVILEGED_ROLES and caller_role != "owner":
        raise ForbiddenError(message)


def _group_overrides(
    overrides: list[tuple[str, str, bool]],
) -> dict[str, dict[str, bool]]:
    by_role: dict[str, dict[str, bool]] = {}
    for role, permission, granted in overrides:
        by_role.setdefault(role, {})[permission] = granted
    return by_role


class TeamService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        repo: TeamRepository | None = None,
        permissions: TeamPermissionPort | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._repo = repo or TeamRepository()
        self._permissions: TeamPermissionPort = permissions or self._repo

    def _secret(self) -> str:
        secret = self._settings.session_secret_value
        if not secret:
            raise AppError(
                ErrorCode.AUTH_NOT_CONFIGURED,
                "Authentication is not configured",
                503,
            )
        return secret

    def _guard(self) -> TeamIdempotencyGuard:
        return TeamIdempotencyGuard(
            session_factory=self._session_factory,
            ttl_seconds=self._settings.auth_idempotency_ttl_seconds,
        )

    def _expose_invite_token(self, raw_token: str) -> str | None:
        if self._settings.app_env in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
            return raw_token
        return None

    async def _resolve_race(
        self,
        guard: TeamIdempotencyGuard,
        *,
        actor_user_id: uuid.UUID,
        key: str,
        operation: str,
        request_hash: str,
        model: type[ModelT],
    ) -> ModelT | None:
        raced = await guard.resolve_race(
            actor_user_id=actor_user_id,
            key=key,
            operation=operation,
            request_hash=request_hash,
        )
        if raced is None:
            return None
        return model.model_validate(raced.response_payload)

    async def _replay_model(
        self,
        guard: TeamIdempotencyGuard,
        *,
        actor_user_id: uuid.UUID,
        key: str,
        operation: str,
        request_hash: str,
        model: type[ModelT],
    ) -> ModelT | None:
        replay = await guard.replay(
            actor_user_id=actor_user_id,
            key=key,
            operation=operation,
            request_hash=request_hash,
        )
        if replay is None:
            return None
        return model.model_validate(replay.response_payload)

    async def _require_active_tenant_locked(
        self, session: AsyncSession, tenant_id: uuid.UUID
    ) -> Tenant:
        tenant = await self._repo.lock_tenant(session, tenant_id)
        if tenant is None or tenant.status != "active":
            raise WorkspaceUnavailableError()
        await self._repo.set_tenant_context(session, tenant.id)
        return tenant

    async def _require_active_membership(
        self, session: AsyncSession, identity: Identity
    ) -> tuple[Tenant, WorkspaceMembership]:
        tenant = await session.get(Tenant, identity.tenant_id)
        if tenant is None or tenant.status != "active":
            raise WorkspaceUnavailableError()
        await self._repo.set_tenant_context(session, tenant.id)
        membership = await self._repo.get_membership(
            session, tenant_id=tenant.id, user_id=identity.user_id
        )
        if not _is_active_membership(membership):
            raise WorkspaceUnavailableError()
        return tenant, membership

    async def _assert_membership_permission(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        membership: WorkspaceMembership | None,
        permission: str,
    ) -> WorkspaceMembership:
        if not _is_active_membership(membership):
            raise WorkspaceUnavailableError()
        effective = await self._permissions.effective_permissions(
            session, tenant_id=tenant_id, role=membership.role
        )
        if permission not in effective:
            raise ForbiddenError()
        return membership

    async def _check_permission(
        self, session: AsyncSession, identity: Identity, permission: str
    ) -> tuple[Tenant, WorkspaceMembership]:
        tenant, membership = await self._require_active_membership(session, identity)
        await self._assert_membership_permission(
            session, tenant_id=tenant.id, membership=membership, permission=permission
        )
        return tenant, membership

    async def _check_any_permission(
        self, session: AsyncSession, identity: Identity, permissions: frozenset[str]
    ) -> tuple[Tenant, WorkspaceMembership]:
        tenant, membership = await self._require_active_membership(session, identity)
        effective = await self._permissions.effective_permissions(
            session, tenant_id=tenant.id, role=membership.role
        )
        if not effective.intersection(permissions):
            raise ForbiddenError()
        return tenant, membership

    async def _check_owner_permission(
        self, session: AsyncSession, identity: Identity
    ) -> tuple[Tenant, WorkspaceMembership]:
        tenant, membership = await self._check_permission(
            session, identity, "team:manage_permissions"
        )
        if membership.role != "owner":
            raise ForbiddenError("Only workspace owners can manage role permissions")
        return tenant, membership

    async def _assert_owner_not_sole(
        self, session: AsyncSession, tenant_id: uuid.UUID, role: str, message: str
    ) -> None:
        if role != "owner":
            return
        if await self._repo.count_active_owners(session, tenant_id) <= 1:
            raise AccountOwnershipConflictError(message)

    async def _build_permissions_data(
        self, session: AsyncSession, tenant_id: uuid.UUID
    ) -> TeamPermissionsData:
        overrides = await self._repo.list_permission_overrides(session, tenant_id=tenant_id)
        by_role = _group_overrides([(o.role, o.permission, o.granted) for o in overrides])
        defaults = {role: sorted(BUILTIN_ROLE_PERMS[role]) for role in ALL_ROLES}
        effective = {
            role: sorted(resolve_effective_permissions(role, by_role.get(role)))
            for role in ALL_ROLES
        }
        summaries = [
            TeamPermissionOverrideSummary(
                role=item.role,
                permission=item.permission,
                granted=item.granted,
                version=item.version,
                updated_at=item.updated_at,
            )
            for item in overrides
        ]
        return TeamPermissionsData(defaults=defaults, overrides=summaries, effective=effective)

    async def _validate_reassignment_target(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        target_user_id: uuid.UUID,
        reassign_to_user_id: uuid.UUID | None,
        locked_users: dict[uuid.UUID, User | None],
        locked_memberships: dict[uuid.UUID, WorkspaceMembership | None],
    ) -> uuid.UUID:
        if reassign_to_user_id is None or reassign_to_user_id == target_user_id:
            raise ActiveWorkUnassignedError()
        assignee_user = locked_users.get(reassign_to_user_id)
        assignee_membership = locked_memberships.get(reassign_to_user_id)
        if not _is_active_user(assignee_user) or not _is_active_membership(assignee_membership):
            raise ActiveWorkUnassignedError()
        effective = await self._permissions.effective_permissions(
            session, tenant_id=tenant_id, role=assignee_membership.role
        )
        if "jobs:write" not in effective:
            raise ActiveWorkUnassignedError("Reassignment target must have jobs:write permission")
        return reassign_to_user_id

    async def _reassign_active_jobs(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        target_user_id: uuid.UUID,
        reassign_to_user_id: uuid.UUID | None,
        locked_users: dict[uuid.UUID, User | None],
        locked_memberships: dict[uuid.UUID, WorkspaceMembership | None],
    ) -> int:
        active_jobs = await self._repo.list_active_jobs_for_update(
            session, tenant_id=tenant_id, user_id=target_user_id
        )
        if not active_jobs:
            return 0
        assignee_id = await self._validate_reassignment_target(
            session,
            tenant_id=tenant_id,
            target_user_id=target_user_id,
            reassign_to_user_id=reassign_to_user_id,
            locked_users=locked_users,
            locked_memberships=locked_memberships,
        )
        for job in active_jobs:
            job.user_id = assignee_id
            await self._repo.append_job_event(
                session,
                job_id=job.id,
                tenant_id=tenant_id,
                event_type="job.reassigned",
                message="Job reassigned on member removal",
                payload={
                    "from_user_id": str(target_user_id),
                    "to_user_id": str(assignee_id),
                },
            )
        await session.flush()
        return len(active_jobs)

    async def _execute_invite(
        self,
        *,
        identity: Identity,
        body: TeamInviteRequest,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
        token_hash: str,
        expires_at: datetime,
    ) -> TeamInviteData:
        async with self._session_factory() as session, session.begin():
            tenant = await self._require_active_tenant_locked(session, identity.tenant_id)
            caller = await self._repo.get_membership(
                session, tenant_id=tenant.id, user_id=identity.user_id
            )
            caller = await self._assert_membership_permission(
                session, tenant_id=tenant.id, membership=caller, permission="team:invite"
            )
            _assert_can_manage_target(
                caller.role,
                body.role,
                "Only workspace owners can invite admin members",
            )
            await self._repo.expire_overdue_invitations(
                session, tenant_id=tenant.id, now=datetime.now(UTC)
            )
            existing = await self._repo.get_active_membership_by_email(
                session, tenant_id=tenant.id, email=body.email
            )
            if existing is not None:
                raise MemberAlreadyExistsError()
            role_permissions = sorted(
                await self._permissions.effective_permissions(
                    session, tenant_id=tenant.id, role=body.role
                )
            )
            invitation = await self._repo.create_invitation(
                session,
                tenant_id=tenant.id,
                email=body.email,
                role=body.role,
                permissions=role_permissions,
                token_hash=token_hash,
                invited_by_user_id=identity.user_id,
                expires_at=expires_at,
            )
            payload = TeamInviteData(
                status="invited",
                invitation=_to_invitation_summary(invitation),
                event_type="team.invited.v1",
                invite_token=None,
            )
            await create_audit_log(
                session,
                tenant_id=tenant.id,
                user_id=identity.user_id,
                action="team.invited.v1",
                resource_type="team_invitation",
                resource_id=str(invitation.id),
                details={
                    "email": invitation.email,
                    "role": invitation.role,
                    "permissions": list(invitation.permissions or []),
                    "expires_at": invitation.expires_at.isoformat(),
                    "reason": body.reason,
                },
            )
            await guard.record(
                session,
                actor_user_id=identity.user_id,
                key=key,
                operation=INVITE_OPERATION,
                request_hash=request_hash,
                response_status=201,
                response_payload=payload.model_dump(mode="json"),
            )
            return payload

    async def invite_member(
        self,
        *,
        identity: Identity,
        body: TeamInviteRequest,
        idempotency_key: str,
    ) -> TeamInviteData:
        secret = self._secret()
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            INVITE_OPERATION,
            str(identity.tenant_id),
            body.email,
            body.role,
            body.expires_in_hours,
            body.reason,
        )
        guard = self._guard()
        async with self._session_factory() as auth_session:
            _, caller = await self._check_permission(auth_session, identity, "team:invite")
            _assert_can_manage_target(
                caller.role,
                body.role,
                "Only workspace owners can invite admin members",
            )

        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=INVITE_OPERATION,
            request_hash=request_hash,
            model=TeamInviteData,
        )
        if replayed is not None:
            return replayed.model_copy(update={"invite_token": None})

        raw_token = generate_invite_token()
        token_hash = hash_invite_token(raw_token, secret)
        expires_at = datetime.now(UTC) + timedelta(hours=body.expires_in_hours)
        try:
            stored = await self._execute_invite(
                identity=identity,
                body=body,
                guard=guard,
                key=key,
                request_hash=request_hash,
                token_hash=token_hash,
                expires_at=expires_at,
            )
        except IntegrityError as exc:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=INVITE_OPERATION,
                request_hash=request_hash,
                model=TeamInviteData,
            )
            if raced is not None:
                return raced.model_copy(update={"invite_token": None})
            if _is_pending_unique_violation(exc):
                raise InvitationConflictError() from exc
            raise
        return stored.model_copy(update={"invite_token": self._expose_invite_token(raw_token)})

    async def list_invitations(
        self,
        *,
        identity: Identity,
        status: str | None,
        limit: int,
        offset: int,
    ) -> TeamInvitationListData:
        async with self._session_factory() as session, session.begin():
            tenant, _ = await self._check_permission(session, identity, "team:invite")
            await self._repo.expire_overdue_invitations(
                session, tenant_id=tenant.id, now=datetime.now(UTC)
            )
            rows, total = await self._repo.list_invitations(
                session, tenant_id=tenant.id, status=status, limit=limit, offset=offset
            )
        return TeamInvitationListData(
            items=[_to_invitation_summary(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def _execute_revoke(
        self,
        *,
        identity: Identity,
        invitation_id: uuid.UUID,
        body: TeamInvitationRevokeRequest,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
    ) -> TeamInvitationDecisionData | None:
        now = datetime.now(UTC)
        async with self._session_factory() as session, session.begin():
            tenant = await self._require_active_tenant_locked(session, identity.tenant_id)
            caller = await self._repo.get_membership_for_update(
                session, tenant_id=tenant.id, user_id=identity.user_id
            )
            caller = await self._assert_membership_permission(
                session, tenant_id=tenant.id, membership=caller, permission="team:invite"
            )
            invitation = await self._repo.get_invitation_by_id_for_update(
                session, tenant_id=tenant.id, invitation_id=invitation_id
            )
            if invitation is None or invitation.status != "pending":
                raise InvitationUnavailableError()
            if await self._expire_if_needed(session, invitation, now):
                return None
            _assert_can_manage_target(
                caller.role,
                invitation.role,
                "Only workspace owners can revoke admin invitations",
            )
            if invitation.version != body.expected_version:
                raise VersionConflictError("Invitation was updated; reload and retry")
            invitation.status = "revoked"
            invitation.revoked_at = now
            invitation.version += 1
            await session.flush()
            data = TeamInvitationDecisionData(
                status="revoked",
                invitation=_to_invitation_summary(invitation),
                event_type="team.invitation_revoked.v1",
            )
            await create_audit_log(
                session,
                tenant_id=tenant.id,
                user_id=identity.user_id,
                action="team.invitation_revoked.v1",
                resource_type="team_invitation",
                resource_id=str(invitation.id),
                details={
                    "email": invitation.email,
                    "version": invitation.version,
                    "reason": body.reason,
                },
            )
            await guard.record(
                session,
                actor_user_id=identity.user_id,
                key=key,
                operation=REVOKE_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=data.model_dump(mode="json"),
            )
            return data

    async def revoke_invitation(
        self,
        *,
        identity: Identity,
        invitation_id: uuid.UUID,
        body: TeamInvitationRevokeRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            REVOKE_OPERATION,
            str(identity.tenant_id),
            str(invitation_id),
            body.expected_version,
            body.reason,
        )
        guard = self._guard()
        async with self._session_factory() as auth_session:
            await self._check_permission(auth_session, identity, "team:invite")

        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=REVOKE_OPERATION,
            request_hash=request_hash,
            model=TeamInvitationDecisionData,
        )
        if replayed is not None:
            return replayed

        try:
            result = await self._execute_revoke(
                identity=identity,
                invitation_id=invitation_id,
                body=body,
                guard=guard,
                key=key,
                request_hash=request_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=REVOKE_OPERATION,
                request_hash=request_hash,
                model=TeamInvitationDecisionData,
            )
            if raced is not None:
                return raced
            raise
        if result is None:
            raise InvitationUnavailableError()
        return result

    async def _lock_pending_invitation_for_user(
        self,
        session: AsyncSession,
        *,
        user: User | None,
        caller_email: str,
        token_hash: str,
        require_verified: bool,
    ) -> tuple[User, TeamInvitation]:
        if not _is_active_user(user):
            raise InvitationUnavailableError()
        if require_verified and user.email_verified_at is None:
            raise InvitationUnavailableError()
        invitation = await self._repo.get_invitation_by_token_hash_for_update(
            session, token_hash=token_hash
        )
        if invitation is None or invitation.status != "pending":
            raise InvitationUnavailableError()
        if invitation.email != caller_email or user.email.strip().lower() != caller_email:
            raise InvitationUnavailableError()
        return user, invitation

    async def _expire_if_needed(
        self, session: AsyncSession, invitation: TeamInvitation, now: datetime
    ) -> bool:
        if not _is_expired(invitation.expires_at, now):
            return False
        invitation.status = "expired"
        invitation.version += 1
        await session.flush()
        return True

    async def _upsert_accepted_membership(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID, role: str
    ) -> WorkspaceMembership:
        membership = await self._repo.get_membership_for_update(
            session, tenant_id=tenant_id, user_id=user_id
        )
        if _is_active_membership(membership):
            raise MemberAlreadyExistsError()
        if membership is None:
            membership = WorkspaceMembership(
                tenant_id=tenant_id,
                user_id=user_id,
                role=role,
                status="active",
            )
            session.add(membership)
            return membership
        membership.role = role
        membership.status = "active"
        return membership

    async def _execute_accept(
        self,
        *,
        identity: Identity,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
        token_hash: str,
    ) -> TeamInvitationDecisionData | None:
        now = datetime.now(UTC)
        caller_email = identity.email.strip().lower()
        async with self._session_factory() as session, session.begin():
            tenant_id = await self._repo.get_invitation_tenant_id_by_token_hash(
                session, token_hash=token_hash
            )
            if tenant_id is None:
                raise InvitationUnavailableError()
            tenant = await self._repo.lock_tenant(session, tenant_id)
            user_record = await self._repo.lock_user(session, identity.user_id)
            user, invitation = await self._lock_pending_invitation_for_user(
                session,
                user=user_record,
                caller_email=caller_email,
                token_hash=token_hash,
                require_verified=True,
            )
            if user.role in {"USER", "ADMIN"}:
                raise ForbiddenError("This account cannot join a legacy workspace")
            if invitation.tenant_id != tenant_id:
                raise InvitationUnavailableError()
            if await self._expire_if_needed(session, invitation, now):
                return None
            if tenant is None or tenant.status != "active":
                raise WorkspaceUnavailableError()
            await self._repo.set_tenant_context(session, tenant.id)
            membership = await self._upsert_accepted_membership(
                session, tenant_id=tenant.id, user_id=user.id, role=invitation.role
            )
            invitation.status = "accepted"
            invitation.accepted_at = now
            invitation.accepted_by_user_id = user.id
            invitation.version += 1
            await session.flush()
            result = TeamInvitationDecisionData(
                status="accepted",
                invitation=_to_invitation_summary(invitation),
                membership_id=membership.id,
                event_type="team.invitation_accepted.v1",
            )
            await create_audit_log(
                session,
                tenant_id=tenant.id,
                user_id=user.id,
                action="team.invitation_accepted.v1",
                resource_type="team_invitation",
                resource_id=str(invitation.id),
                details={
                    "membership_id": str(membership.id),
                    "role": invitation.role,
                    "version": invitation.version,
                },
            )
            await guard.record(
                session,
                actor_user_id=user.id,
                key=key,
                operation=ACCEPT_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=result.model_dump(mode="json"),
            )
            return result

    async def accept_invitation(
        self,
        *,
        identity: Identity,
        body: TeamInvitationTokenRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        if identity.role in {"USER", "ADMIN"}:
            raise ForbiddenError("This account cannot join a legacy workspace")
        secret = self._secret()
        key = normalize_key(idempotency_key)
        token_hash = hash_invite_token(body.token, secret)
        request_hash = request_fingerprint(ACCEPT_OPERATION, str(identity.user_id), token_hash)
        guard = self._guard()
        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=ACCEPT_OPERATION,
            request_hash=request_hash,
            model=TeamInvitationDecisionData,
        )
        if replayed is not None:
            return replayed
        try:
            result = await self._execute_accept(
                identity=identity,
                guard=guard,
                key=key,
                request_hash=request_hash,
                token_hash=token_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=ACCEPT_OPERATION,
                request_hash=request_hash,
                model=TeamInvitationDecisionData,
            )
            if raced is not None:
                return raced
            raise
        if result is None:
            raise InvitationUnavailableError()
        return result

    async def _execute_reject(
        self,
        *,
        identity: Identity,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
        token_hash: str,
    ) -> TeamInvitationDecisionData | None:
        now = datetime.now(UTC)
        caller_email = identity.email.strip().lower()
        async with self._session_factory() as session, session.begin():
            tenant_id = await self._repo.get_invitation_tenant_id_by_token_hash(
                session, token_hash=token_hash
            )
            if tenant_id is None:
                raise InvitationUnavailableError()
            await self._repo.lock_tenant(session, tenant_id)
            user_record = await self._repo.get_user_by_id(session, identity.user_id)
            user, invitation = await self._lock_pending_invitation_for_user(
                session,
                user=user_record,
                caller_email=caller_email,
                token_hash=token_hash,
                require_verified=False,
            )
            if invitation.tenant_id != tenant_id:
                raise InvitationUnavailableError()
            if await self._expire_if_needed(session, invitation, now):
                return None
            await self._repo.set_tenant_context(session, invitation.tenant_id)
            invitation.status = "rejected"
            invitation.version += 1
            await session.flush()
            result = TeamInvitationDecisionData(
                status="rejected",
                invitation=_to_invitation_summary(invitation),
                event_type="team.invitation_rejected.v1",
            )
            await create_audit_log(
                session,
                tenant_id=invitation.tenant_id,
                user_id=user.id,
                action="team.invitation_rejected.v1",
                resource_type="team_invitation",
                resource_id=str(invitation.id),
                details={"email": invitation.email, "version": invitation.version},
            )
            await guard.record(
                session,
                actor_user_id=user.id,
                key=key,
                operation=REJECT_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=result.model_dump(mode="json"),
            )
            return result

    async def reject_invitation(
        self,
        *,
        identity: Identity,
        body: TeamInvitationTokenRequest,
        idempotency_key: str,
    ) -> TeamInvitationDecisionData:
        secret = self._secret()
        key = normalize_key(idempotency_key)
        token_hash = hash_invite_token(body.token, secret)
        request_hash = request_fingerprint(REJECT_OPERATION, str(identity.user_id), token_hash)
        guard = self._guard()
        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=REJECT_OPERATION,
            request_hash=request_hash,
            model=TeamInvitationDecisionData,
        )
        if replayed is not None:
            return replayed
        try:
            result = await self._execute_reject(
                identity=identity,
                guard=guard,
                key=key,
                request_hash=request_hash,
                token_hash=token_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=REJECT_OPERATION,
                request_hash=request_hash,
                model=TeamInvitationDecisionData,
            )
            if raced is not None:
                return raced
            raise
        if result is None:
            raise InvitationUnavailableError()
        return result

    async def list_members(
        self, *, identity: Identity, limit: int, offset: int
    ) -> TeamMemberListData:
        async with self._session_factory() as session:
            tenant, _ = await self._check_any_permission(
                session, identity, frozenset({"team:view_activity", "team:manage_members"})
            )
            rows, total = await self._repo.list_members_with_job_counts(
                session, tenant_id=tenant.id, limit=limit, offset=offset
            )
            overrides = await self._repo.list_permission_overrides(session, tenant_id=tenant.id)
        by_role = _group_overrides([(o.role, o.permission, o.granted) for o in overrides])
        items = [
            TeamMemberSummary(
                member_id=membership.id,
                user_id=user.id,
                email=user.email,
                role=membership.role,
                status=membership.status,
                effective_permissions=sorted(
                    resolve_effective_permissions(membership.role, by_role.get(membership.role))
                ),
                active_jobs_count=active_jobs_count,
                created_at=membership.created_at,
            )
            for membership, user, active_jobs_count in rows
        ]
        return TeamMemberListData(items=items, total=total, limit=limit, offset=offset)

    async def _lock_role_update_memberships(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        caller_user_id: uuid.UUID,
        member_id: uuid.UUID,
    ) -> tuple[WorkspaceMembership, WorkspaceMembership]:
        target_lookup = await self._repo.get_membership_by_id(
            session, tenant_id=tenant_id, member_id=member_id
        )
        if not _is_active_membership(target_lookup):
            caller_only = await self._repo.get_membership_for_update(
                session, tenant_id=tenant_id, user_id=caller_user_id
            )
            await self._assert_membership_permission(
                session,
                tenant_id=tenant_id,
                membership=caller_only,
                permission="team:manage_roles",
            )
            raise NotFoundError(ErrorCode.NOT_FOUND, "Member not found")
        locked: dict[uuid.UUID, WorkspaceMembership | None] = {}
        for user_id in sorted({caller_user_id, target_lookup.user_id}, key=str):
            locked[user_id] = await self._repo.get_membership_for_update(
                session, tenant_id=tenant_id, user_id=user_id
            )
        caller = await self._assert_membership_permission(
            session,
            tenant_id=tenant_id,
            membership=locked.get(caller_user_id),
            permission="team:manage_roles",
        )
        target = locked.get(target_lookup.user_id)
        if target is None or target.id != member_id or target.status != "active":
            raise NotFoundError(ErrorCode.NOT_FOUND, "Member not found")
        return caller, target

    async def _apply_role_change(
        self,
        session: AsyncSession,
        *,
        tenant: Tenant,
        actor_user_id: uuid.UUID,
        target: WorkspaceMembership,
        new_role: str,
        reason: str | None,
    ) -> None:
        if target.role == new_role:
            return
        previous_role = target.role
        target.role = new_role
        tenant.version += 1
        await session.flush()
        await create_audit_log(
            session,
            tenant_id=tenant.id,
            user_id=actor_user_id,
            action="team.role_updated.v1",
            resource_type="team_member",
            resource_id=str(target.id),
            details={
                "target_user_id": str(target.user_id),
                "previous_role": previous_role,
                "role": new_role,
                "version": tenant.version,
                "reason": reason,
            },
        )

    async def _execute_role_update(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamRoleUpdateRequest,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
    ) -> TeamRoleUpdateData:
        async with self._session_factory() as session, session.begin():
            tenant = await self._require_active_tenant_locked(session, identity.tenant_id)
            caller, target = await self._lock_role_update_memberships(
                session,
                tenant_id=tenant.id,
                caller_user_id=identity.user_id,
                member_id=member_id,
            )
            _assert_can_manage_target(
                caller.role,
                target.role,
                "Only workspace owners can modify owner or admin roles",
            )
            _assert_can_manage_target(
                caller.role,
                body.role,
                "Only workspace owners can assign owner or admin roles",
            )
            if tenant.version != body.expected_version:
                raise VersionConflictError()
            await self._assert_owner_not_sole(
                session,
                tenant.id,
                target.role,
                "Cannot demote the sole active workspace owner",
            )
            await self._apply_role_change(
                session,
                tenant=tenant,
                actor_user_id=identity.user_id,
                target=target,
                new_role=body.role,
                reason=body.reason,
            )
            effective = await self._permissions.effective_permissions(
                session, tenant_id=tenant.id, role=target.role
            )
            data = TeamRoleUpdateData(
                member_id=target.id,
                user_id=target.user_id,
                role=target.role,
                effective_permissions=sorted(effective),
                version=tenant.version,
                event_type="team.role_updated.v1",
            )
            await guard.record(
                session,
                actor_user_id=identity.user_id,
                key=key,
                operation=ROLE_UPDATE_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=data.model_dump(mode="json"),
            )
            return data

    async def update_member_role(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamRoleUpdateRequest,
        idempotency_key: str,
    ) -> TeamRoleUpdateData:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            ROLE_UPDATE_OPERATION,
            str(identity.tenant_id),
            str(member_id),
            body.role,
            body.expected_version,
            body.reason,
        )
        guard = self._guard()
        async with self._session_factory() as auth_session:
            await self._check_permission(auth_session, identity, "team:manage_roles")
        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=ROLE_UPDATE_OPERATION,
            request_hash=request_hash,
            model=TeamRoleUpdateData,
        )
        if replayed is not None:
            return replayed
        try:
            return await self._execute_role_update(
                identity=identity,
                member_id=member_id,
                body=body,
                guard=guard,
                key=key,
                request_hash=request_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=ROLE_UPDATE_OPERATION,
                request_hash=request_hash,
                model=TeamRoleUpdateData,
            )
            if raced is not None:
                return raced
            raise

    async def get_permissions(self, *, identity: Identity) -> TeamPermissionsData:
        async with self._session_factory() as session:
            tenant, _ = await self._check_permission(session, identity, "workspace:use")
            return await self._build_permissions_data(session, tenant.id)

    async def _execute_permission_update(
        self,
        *,
        identity: Identity,
        body: TeamPermissionUpdateRequest,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
    ) -> TeamPermissionsData:
        async with self._session_factory() as session, session.begin():
            tenant = await self._require_active_tenant_locked(session, identity.tenant_id)
            caller = await self._repo.get_membership_for_update(
                session, tenant_id=tenant.id, user_id=identity.user_id
            )
            if not _is_active_membership(caller):
                raise WorkspaceUnavailableError()
            if caller.role != "owner":
                raise ForbiddenError("Only workspace owners can manage permission overrides")
            if body.permission == "team:manage_permissions":
                raise ForbiddenError(
                    "team:manage_permissions is reserved exclusively for workspace owners"
                )
            override = await self._repo.upsert_permission_override(
                session,
                tenant_id=tenant.id,
                role=body.role,
                permission=body.permission,
                granted=body.granted,
                updated_by_user_id=identity.user_id,
            )
            data = await self._build_permissions_data(session, tenant.id)
            await create_audit_log(
                session,
                tenant_id=tenant.id,
                user_id=identity.user_id,
                action="team.permission_updated.v1",
                resource_type="team_role_permission",
                resource_id=str(override.id),
                details={
                    "role": body.role,
                    "permission": body.permission,
                    "granted": body.granted,
                    "version": override.version,
                },
            )
            await guard.record(
                session,
                actor_user_id=identity.user_id,
                key=key,
                operation=PERMISSION_UPDATE_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=data.model_dump(mode="json"),
            )
            return data

    async def update_permission(
        self,
        *,
        identity: Identity,
        body: TeamPermissionUpdateRequest,
        idempotency_key: str,
    ) -> TeamPermissionsData:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            PERMISSION_UPDATE_OPERATION,
            str(identity.tenant_id),
            body.role,
            body.permission,
            body.granted,
        )
        guard = self._guard()
        async with self._session_factory() as auth_session:
            await self._check_owner_permission(auth_session, identity)

        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=PERMISSION_UPDATE_OPERATION,
            request_hash=request_hash,
            model=TeamPermissionsData,
        )
        if replayed is not None:
            return replayed
        try:
            return await self._execute_permission_update(
                identity=identity,
                body=body,
                guard=guard,
                key=key,
                request_hash=request_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=PERMISSION_UPDATE_OPERATION,
                request_hash=request_hash,
                model=TeamPermissionsData,
            )
            if raced is not None:
                return raced
            raise

    async def list_activity(
        self, *, identity: Identity, limit: int, offset: int
    ) -> TeamActivityListData:
        async with self._session_factory() as session:
            tenant, _ = await self._check_any_permission(
                session, identity, frozenset({"team:view_activity", "team:manage_members"})
            )
            rows, total = await self._repo.list_team_activity(
                session, tenant_id=tenant.id, limit=limit, offset=offset
            )
        items = [
            TeamActivityItem(
                id=row.id,
                action=row.action,
                resource_type=row.resource_type,
                resource_id=row.resource_id,
                actor_user_id=row.user_id,
                details=row.details,
                created_at=row.created_at,
            )
            for row in rows
        ]
        return TeamActivityListData(items=items, total=total, limit=limit, offset=offset)

    async def _lock_removal_participants(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        caller_user_id: uuid.UUID,
        target_user_id: uuid.UUID,
        reassign_to_user_id: uuid.UUID | None,
    ) -> tuple[dict[uuid.UUID, User | None], dict[uuid.UUID, WorkspaceMembership | None]]:
        user_ids = {caller_user_id, target_user_id}
        if reassign_to_user_id is not None:
            user_ids.add(reassign_to_user_id)
        ordered_ids = sorted(user_ids, key=str)
        locked_users: dict[uuid.UUID, User | None] = {}
        for user_id in ordered_ids:
            locked_users[user_id] = await self._repo.lock_user(session, user_id)
        locked_memberships: dict[uuid.UUID, WorkspaceMembership | None] = {}
        for user_id in ordered_ids:
            locked_memberships[user_id] = await self._repo.get_membership_for_update(
                session, tenant_id=tenant_id, user_id=user_id
            )
        return locked_users, locked_memberships

    async def _assert_removable_target(
        self,
        session: AsyncSession,
        *,
        tenant: Tenant,
        caller: WorkspaceMembership,
        target: WorkspaceMembership | None,
        member_id: uuid.UUID,
        expected_version: int,
    ) -> WorkspaceMembership:
        if target is None or target.id != member_id:
            raise NotFoundError(ErrorCode.NOT_FOUND, "Member not found")
        if target.status == "revoked":
            raise AppError(ErrorCode.EXECUTION_CONFLICT, "Member is already removed", 409)
        _assert_can_manage_target(
            caller.role,
            target.role,
            "Only workspace owners can remove owner or admin members",
        )
        if tenant.version != expected_version:
            raise VersionConflictError()
        await self._assert_owner_not_sole(
            session,
            tenant.id,
            target.role,
            "Cannot remove the sole active workspace owner",
        )
        return target

    async def _execute_remove_member(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamMemberRemoveRequest,
        guard: TeamIdempotencyGuard,
        key: str,
        request_hash: str,
    ) -> TeamMemberRemoveData:
        now = datetime.now(UTC)
        async with self._session_factory() as session, session.begin():
            tenant = await self._require_active_tenant_locked(session, identity.tenant_id)
            target_lookup = await self._repo.get_membership_by_id(
                session, tenant_id=tenant.id, member_id=member_id
            )
            if target_lookup is None:
                caller_only = await self._repo.get_membership_for_update(
                    session, tenant_id=tenant.id, user_id=identity.user_id
                )
                await self._assert_membership_permission(
                    session,
                    tenant_id=tenant.id,
                    membership=caller_only,
                    permission="team:manage_members",
                )
                raise NotFoundError(ErrorCode.NOT_FOUND, "Member not found")
            locked_users, locked_memberships = await self._lock_removal_participants(
                session,
                tenant_id=tenant.id,
                caller_user_id=identity.user_id,
                target_user_id=target_lookup.user_id,
                reassign_to_user_id=body.reassign_to_user_id,
            )
            caller = await self._assert_membership_permission(
                session,
                tenant_id=tenant.id,
                membership=locked_memberships.get(identity.user_id),
                permission="team:manage_members",
            )
            target = await self._assert_removable_target(
                session,
                tenant=tenant,
                caller=caller,
                target=locked_memberships.get(target_lookup.user_id),
                member_id=member_id,
                expected_version=body.expected_version,
            )
            reassigned_jobs_count = await self._reassign_active_jobs(
                session,
                tenant_id=tenant.id,
                target_user_id=target.user_id,
                reassign_to_user_id=body.reassign_to_user_id,
                locked_users=locked_users,
                locked_memberships=locked_memberships,
            )
            target.status = "revoked"
            revoked_sessions_count = await self._repo.revoke_member_sessions(
                session,
                tenant_id=tenant.id,
                user_id=target.user_id,
                reason="member_removed",
                revoked_at=now,
            )
            tenant.version += 1
            await session.flush()
            data = TeamMemberRemoveData(
                member_id=target.id,
                user_id=target.user_id,
                status="revoked",
                reassigned_jobs_count=reassigned_jobs_count,
                revoked_sessions_count=revoked_sessions_count,
                version=tenant.version,
                event_type="team.member_removed.v1",
            )
            await create_audit_log(
                session,
                tenant_id=tenant.id,
                user_id=identity.user_id,
                action="team.member_removed.v1",
                resource_type="team_member",
                resource_id=str(target.id),
                details={
                    "target_user_id": str(target.user_id),
                    "reassigned_jobs_count": reassigned_jobs_count,
                    "revoked_sessions_count": revoked_sessions_count,
                    "reason": body.reason,
                    "version": tenant.version,
                },
            )
            await guard.record(
                session,
                actor_user_id=identity.user_id,
                key=key,
                operation=REMOVE_OPERATION,
                request_hash=request_hash,
                response_status=200,
                response_payload=data.model_dump(mode="json"),
            )
            return data

    async def remove_member(
        self,
        *,
        identity: Identity,
        member_id: uuid.UUID,
        body: TeamMemberRemoveRequest,
        idempotency_key: str,
    ) -> TeamMemberRemoveData:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            REMOVE_OPERATION,
            str(identity.tenant_id),
            str(member_id),
            body.expected_version,
            str(body.reassign_to_user_id) if body.reassign_to_user_id else None,
            body.reason,
        )
        guard = self._guard()
        async with self._session_factory() as auth_session:
            await self._check_permission(auth_session, identity, "team:manage_members")
        replayed = await self._replay_model(
            guard,
            actor_user_id=identity.user_id,
            key=key,
            operation=REMOVE_OPERATION,
            request_hash=request_hash,
            model=TeamMemberRemoveData,
        )
        if replayed is not None:
            return replayed
        try:
            return await self._execute_remove_member(
                identity=identity,
                member_id=member_id,
                body=body,
                guard=guard,
                key=key,
                request_hash=request_hash,
            )
        except IntegrityError:
            raced = await self._resolve_race(
                guard,
                actor_user_id=identity.user_id,
                key=key,
                operation=REMOVE_OPERATION,
                request_hash=request_hash,
                model=TeamMemberRemoveData,
            )
            if raced is not None:
                return raced
            raise
