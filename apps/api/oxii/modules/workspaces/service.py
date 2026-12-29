from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, cast

import jwt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.database import tenant_session_scope
from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    VersionConflictError,
    WorkspaceUnavailableError,
)
from oxii.core.security import JWT_ALGORITHM, SESSION_AUDIENCE, SESSION_ISSUER, Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.workspaces.idempotency import (
    WorkspaceIdempotencyGuard,
    normalize_key,
    request_fingerprint,
)
from oxii.modules.workspaces.models import WorkspaceIdempotencyRecord, WorkspaceMembership
from oxii.modules.workspaces.ports import WorkspaceMembershipPort
from oxii.modules.workspaces.repository import WorkspaceRepository
from oxii.modules.workspaces.schemas import (
    BranchCreateRequest,
    BranchSummary,
    BranchUpdateRequest,
    Currency,
    OwnershipTransferData,
    OwnershipTransferRequest,
    WorkspaceArchiveData,
    WorkspaceArchiveRequest,
    WorkspaceCreateRequest,
    WorkspaceDetail,
    WorkspaceListData,
    WorkspaceMemberListData,
    WorkspaceMemberSummary,
    WorkspaceSelectRequest,
    WorkspaceSessionData,
    WorkspaceSummary,
    WorkspaceSwitchRequest,
    WorkspaceUpdateRequest,
)

WorkspaceEventType = Literal["workspace.active.v1", "workspace.switched.v1"]

SELECT_OPERATION = "workspace_select"
SWITCH_OPERATION = "workspace_switch"
CREATE_OPERATION = "workspace_create"
UPDATE_OPERATION = "workspace_update"
BRANCH_CREATE_OPERATION = "branch_create"
BRANCH_UPDATE_OPERATION = "branch_update"
TRANSFER_OPERATION = "workspace_ownership_transfer"
ARCHIVE_OPERATION = "workspace_archive"


def _sign_session_token(
    *,
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    email: str,
    role: str,
    secret: str,
    session_id: uuid.UUID,
    issued_at: datetime,
    expires_at: datetime,
) -> str:
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "email": email,
        "role": role,
        "iss": SESSION_ISSUER,
        "aud": SESSION_AUDIENCE,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": str(session_id),
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def _as_currency(value: str | None) -> Currency:
    if value is None or value == "IDR":
        return "IDR"
    raise AppError(ErrorCode.VALIDATION_ERROR, "Unsupported workspace currency", 422)


class WorkspaceService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        repo: WorkspaceRepository | None = None,
        memberships: WorkspaceMembershipPort | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._repo = repo or WorkspaceRepository()
        self._memberships: WorkspaceMembershipPort = memberships or self._repo

    def _secret(self) -> str:
        secret = self._settings.session_secret_value
        if not secret:
            raise AppError(
                ErrorCode.AUTH_NOT_CONFIGURED,
                "Authentication is not configured",
                503,
            )
        return secret

    def _guard(self) -> WorkspaceIdempotencyGuard:
        return WorkspaceIdempotencyGuard(
            session_factory=self._session_factory,
            ttl_seconds=self._settings.auth_idempotency_ttl_seconds,
        )

    async def _build_detail(
        self,
        session: AsyncSession,
        *,
        tenant: Tenant,
        membership_role: str,
        membership_status: str,
    ) -> WorkspaceDetail:
        await self._repo.set_tenant_context(session, tenant.id)
        setting = await self._repo.get_setting_by_tenant_id(session, tenant.id)
        profile = await self._repo.get_business_profile(session, tenant.id)
        branches = await self._repo.list_branches(session, tenant.id)
        return WorkspaceDetail(
            id=tenant.id,
            tenant_id=tenant.id,
            name=tenant.name,
            slug=tenant.slug,
            workspace_slug=tenant.slug,
            status=tenant.status,
            version=tenant.version,
            membership_role=membership_role,
            membership_status=membership_status,
            currency=_as_currency(profile.currency if profile is not None else "IDR"),
            timezone=setting.timezone if setting is not None else "Asia/Jakarta",
            business_hours=dict(setting.business_hours) if setting is not None else {},
            branches=[
                BranchSummary(
                    id=branch.id,
                    tenant_id=branch.tenant_id,
                    name=branch.name,
                    code=branch.code,
                )
                for branch in branches
            ],
        )

    async def _replay_workspace_session(
        self, identity: Identity, record: WorkspaceIdempotencyRecord
    ) -> WorkspaceSessionData:
        secret = self._secret()
        payload = record.response_payload
        session_id = uuid.UUID(str(payload["session_id"]))
        target_tenant_id = uuid.UUID(str(payload["workspace_id"]))
        event_type = cast(WorkspaceEventType, str(payload["event_type"]))

        async with self._session_factory() as session, session.begin():
            live = await self._repo.get_live_session(session, session_id)
            if (
                live is None
                or live.user_id != identity.user_id
                or live.tenant_id != target_tenant_id
            ):
                raise UnauthorizedError("Session is no longer valid")
            tenant = await self._repo.get_tenant_by_id(session, target_tenant_id)
            if tenant is None or tenant.status != "active":
                raise UnauthorizedError("Session is no longer valid")
            membership = await self._repo.get_membership(
                session, user_id=identity.user_id, tenant_id=tenant.id
            )
            if membership is None or membership.status != "active":
                raise UnauthorizedError("Session is no longer valid")
            detail = await self._build_detail(
                session,
                tenant=tenant,
                membership_role=membership.role,
                membership_status=membership.status,
            )
            token = _sign_session_token(
                user_id=identity.user_id,
                tenant_id=tenant.id,
                email=identity.email,
                role=membership.role,
                secret=secret,
                session_id=live.id,
                issued_at=live.created_at,
                expires_at=live.expires_at,
            )

        return WorkspaceSessionData(
            status="active",
            event_type=event_type,
            token=token,
            session_id=live.id,
            workspace=detail,
        )

    async def _activate_workspace(
        self,
        *,
        identity: Identity,
        operation: str,
        event_type: WorkspaceEventType,
        idempotency_key: str,
        request_hash: str,
        workspace_id: uuid.UUID | None,
        slug: str | None,
        expected_version: int | None,
    ) -> WorkspaceSessionData:
        secret = self._secret()
        key = normalize_key(idempotency_key)
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=operation,
            request_hash=request_hash,
        )
        if replay is not None:
            return await self._replay_workspace_session(identity, replay)

        now = datetime.now(UTC)
        expires_at = now + timedelta(seconds=self._settings.session_ttl_seconds)
        new_session_id = uuid.uuid4()

        try:
            async with self._session_factory() as session, session.begin():
                if workspace_id is not None:
                    tenant = await self._repo.get_tenant_by_id(
                        session, workspace_id, for_update=True
                    )
                elif slug is not None:
                    tenant = await self._repo.get_tenant_by_slug(session, slug, for_update=True)
                else:
                    raise WorkspaceUnavailableError()

                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                if workspace_id is not None and slug is not None and tenant.slug != slug:
                    raise WorkspaceUnavailableError()

                membership = await self._repo.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                if membership is None or membership.status != "active":
                    raise WorkspaceUnavailableError()

                if expected_version is not None and tenant.version != expected_version:
                    raise VersionConflictError()

                if identity.session_id is not None:
                    await self._repo.revoke_session(
                        session,
                        session_id=identity.session_id,
                        reason="workspace_switched",
                        revoked_at=now,
                    )

                await self._repo.create_session(
                    session,
                    session_id=new_session_id,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    created_at=now,
                    expires_at=expires_at,
                )
                detail = await self._build_detail(
                    session,
                    tenant=tenant,
                    membership_role=membership.role,
                    membership_status=membership.status,
                )
                token = _sign_session_token(
                    user_id=identity.user_id,
                    tenant_id=tenant.id,
                    email=identity.email,
                    role=membership.role,
                    secret=secret,
                    session_id=new_session_id,
                    issued_at=now,
                    expires_at=expires_at,
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    action=event_type,
                    resource_type="workspace",
                    resource_id=str(tenant.id),
                    details={
                        "workspace_slug": tenant.slug,
                        "version": tenant.version,
                        "session_id": str(new_session_id),
                    },
                )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=operation,
                    request_hash=request_hash,
                    response_status=200,
                    response_payload={
                        "status": "active",
                        "event_type": event_type,
                        "workspace_id": str(tenant.id),
                        "workspace_slug": tenant.slug,
                        "version": tenant.version,
                        "session_id": str(new_session_id),
                    },
                )
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=operation,
                request_hash=request_hash,
            )
            if raced is not None:
                return await self._replay_workspace_session(identity, raced)
            raise

        return WorkspaceSessionData(
            status="active",
            event_type=event_type,
            token=token,
            session_id=new_session_id,
            workspace=detail,
        )

    async def select_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceSelectRequest,
        idempotency_key: str,
    ) -> WorkspaceSessionData:
        request_hash = request_fingerprint(SELECT_OPERATION, body.slug, body.expected_version)
        return await self._activate_workspace(
            identity=identity,
            operation=SELECT_OPERATION,
            event_type="workspace.active.v1",
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            workspace_id=None,
            slug=body.slug,
            expected_version=body.expected_version,
        )

    async def switch_workspace(
        self,
        *,
        identity: Identity,
        workspace_id: uuid.UUID,
        body: WorkspaceSwitchRequest,
        idempotency_key: str,
    ) -> WorkspaceSessionData:
        request_hash = request_fingerprint(
            SWITCH_OPERATION, str(workspace_id), body.slug, body.expected_version
        )
        return await self._activate_workspace(
            identity=identity,
            operation=SWITCH_OPERATION,
            event_type="workspace.switched.v1",
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            workspace_id=workspace_id,
            slug=body.slug,
            expected_version=body.expected_version,
        )

    async def list_workspaces(
        self, *, identity: Identity, limit: int, offset: int
    ) -> WorkspaceListData:
        async with self._session_factory() as session:
            has_memberships = await self._repo.has_any_membership(session, identity.user_id)
            if has_memberships:
                rows, total = await self._repo.list_user_memberships(
                    session, user_id=identity.user_id, limit=limit, offset=offset
                )
                items = [
                    WorkspaceSummary(
                        id=tenant.id,
                        name=tenant.name,
                        slug=tenant.slug,
                        status=tenant.status,
                        version=tenant.version,
                        membership_role=membership.role,
                        membership_status=membership.status,
                    )
                    for membership, tenant in rows
                ]
                return WorkspaceListData(items=items, total=total, limit=limit, offset=offset)

            user = await session.get(User, identity.user_id)
            if user is None or user.status != "active":
                return WorkspaceListData(items=[], total=0, limit=limit, offset=offset)
            tenant = await self._repo.get_tenant_by_id(session, user.tenant_id)
            if tenant is None or tenant.status != "active":
                return WorkspaceListData(items=[], total=0, limit=limit, offset=offset)
            summary = WorkspaceSummary(
                id=tenant.id,
                name=tenant.name,
                slug=tenant.slug,
                status=tenant.status,
                version=tenant.version,
                membership_role=user.role,
                membership_status="active",
            )
            page = [summary] if offset == 0 else []
            return WorkspaceListData(items=page, total=1, limit=limit, offset=offset)

    async def create_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceCreateRequest,
        idempotency_key: str,
    ) -> WorkspaceDetail:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            CREATE_OPERATION,
            body.name,
            body.slug,
            body.currency,
            body.timezone,
            body.business_hours,
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=CREATE_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return WorkspaceDetail.model_validate(replay.response_payload)

        try:
            async with self._session_factory() as session, session.begin():
                existing = await self._repo.get_tenant_by_slug(session, body.slug)
                if existing is not None:
                    raise AppError(
                        ErrorCode.EXECUTION_CONFLICT,
                        "Workspace slug is already taken",
                        409,
                    )
                tenant = await self._repo.create_tenant(
                    session, name=body.name, slug=body.slug, status="active"
                )
                membership = await self._repo.create_membership(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    role="owner",
                    status="active",
                )
                await self._repo.set_tenant_context(session, tenant.id)
                await self._repo.create_business_profile(
                    session,
                    tenant_id=tenant.id,
                    name=body.name,
                    currency=body.currency,
                )
                await self._repo.create_setting(
                    session,
                    tenant_id=tenant.id,
                    timezone=body.timezone,
                    business_hours=body.business_hours,
                    version=1,
                )
                detail = WorkspaceDetail(
                    id=tenant.id,
                    tenant_id=tenant.id,
                    name=tenant.name,
                    slug=tenant.slug,
                    workspace_slug=tenant.slug,
                    status=tenant.status,
                    version=tenant.version,
                    membership_role=membership.role,
                    membership_status=membership.status,
                    currency=body.currency,
                    timezone=body.timezone,
                    business_hours=dict(body.business_hours),
                    branches=[],
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    action="workspace.created.v1",
                    resource_type="workspace",
                    resource_id=str(tenant.id),
                    details={"workspace_slug": tenant.slug, "version": tenant.version},
                )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=CREATE_OPERATION,
                    request_hash=request_hash,
                    response_status=201,
                    response_payload=detail.model_dump(mode="json"),
                )
                return detail
        except IntegrityError as exc:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=CREATE_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return WorkspaceDetail.model_validate(raced.response_payload)
            async with self._session_factory() as session:
                duplicate = await self._repo.get_tenant_by_slug(session, body.slug)
            if duplicate is not None:
                raise AppError(
                    ErrorCode.EXECUTION_CONFLICT,
                    "Workspace slug is already taken",
                    409,
                ) from exc
            raise

    async def get_current_workspace(self, *, identity: Identity) -> WorkspaceDetail:
        async with self._session_factory() as session, session.begin():
            tenant = await self._repo.get_tenant_by_id(session, identity.tenant_id)
            if tenant is None or tenant.status != "active":
                raise WorkspaceUnavailableError()
            setting = await self._repo.get_setting_by_tenant_id(session, tenant.id)
            membership = await self._memberships.get_membership(
                session, user_id=identity.user_id, tenant_id=tenant.id
            )
            if membership is not None:
                if membership.status != "active":
                    raise WorkspaceUnavailableError()
                membership_role = membership.role
                membership_status = membership.status
            else:
                membership_role = identity.role
                membership_status = "active"
            await self._repo.set_tenant_context(session, tenant.id)
            profile = await self._repo.get_business_profile(session, tenant.id)
            branches = await self._repo.list_branches(session, tenant.id)

            return WorkspaceDetail(
                id=tenant.id,
                tenant_id=tenant.id,
                name=tenant.name,
                slug=tenant.slug,
                workspace_slug=tenant.slug,
                status=tenant.status,
                version=tenant.version,
                membership_role=membership_role,
                membership_status=membership_status,
                currency=_as_currency(profile.currency if profile is not None else "IDR"),
                timezone=setting.timezone if setting is not None else "Asia/Jakarta",
                business_hours=dict(setting.business_hours) if setting is not None else {},
                branches=[
                    BranchSummary(
                        id=branch.id,
                        tenant_id=branch.tenant_id,
                        name=branch.name,
                        code=branch.code,
                    )
                    for branch in branches
                ],
            )

    async def update_current_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceUpdateRequest,
        idempotency_key: str,
    ) -> WorkspaceDetail:
        if identity.role not in {"owner", "admin"}:
            raise ForbiddenError("Only workspace owners and admins can update workspace settings")

        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            UPDATE_OPERATION,
            str(identity.tenant_id),
            body.expected_version,
            body.name,
            body.currency,
            body.timezone,
            body.business_hours,
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=UPDATE_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return WorkspaceDetail.model_validate(replay.response_payload)

        try:
            async with self._session_factory() as session, session.begin():
                tenant = await self._repo.get_tenant_by_id(
                    session, identity.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._repo.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                role = membership.role if membership is not None else identity.role
                status = membership.status if membership is not None else "active"
                if status != "active" or role not in {"owner", "admin"}:
                    raise ForbiddenError(
                        "Only workspace owners and admins can update workspace settings"
                    )
                if tenant.version != body.expected_version:
                    raise VersionConflictError()

                setting = await self._repo.get_setting_by_tenant_id(
                    session, tenant.id, for_update=True
                )
                await self._repo.set_tenant_context(session, tenant.id)
                profile = await self._repo.get_business_profile(session, tenant.id)

                changed = False
                if body.name is not None and body.name != tenant.name:
                    changed = True
                if body.currency is not None and (
                    profile is None or body.currency != profile.currency
                ):
                    changed = True
                if body.timezone is not None and (
                    setting is None or body.timezone != setting.timezone
                ):
                    changed = True
                if body.business_hours is not None and (
                    setting is None or dict(body.business_hours) != dict(setting.business_hours)
                ):
                    changed = True

                if changed:
                    if body.name is not None:
                        tenant.name = body.name
                    tenant.version += 1

                    if setting is None:
                        setting = await self._repo.create_setting(
                            session,
                            tenant_id=tenant.id,
                            timezone=body.timezone or "Asia/Jakarta",
                            business_hours=dict(body.business_hours or {}),
                            version=tenant.version,
                        )
                    else:
                        if body.timezone is not None:
                            setting.timezone = body.timezone
                        if body.business_hours is not None:
                            setting.business_hours = dict(body.business_hours)
                        setting.version += 1

                    if profile is None:
                        profile = await self._repo.create_business_profile(
                            session,
                            tenant_id=tenant.id,
                            name=tenant.name,
                            currency=body.currency or "IDR",
                        )
                    else:
                        if body.name is not None:
                            profile.name = body.name
                        if body.currency is not None:
                            profile.currency = body.currency

                branches = await self._repo.list_branches(session, tenant.id)
                detail = WorkspaceDetail(
                    id=tenant.id,
                    tenant_id=tenant.id,
                    name=tenant.name,
                    slug=tenant.slug,
                    workspace_slug=tenant.slug,
                    status=tenant.status,
                    version=tenant.version,
                    membership_role=role,
                    membership_status=status,
                    currency=_as_currency(profile.currency if profile is not None else "IDR"),
                    timezone=setting.timezone if setting is not None else "Asia/Jakarta",
                    business_hours=dict(setting.business_hours) if setting is not None else {},
                    branches=[
                        BranchSummary(
                            id=branch.id,
                            tenant_id=branch.tenant_id,
                            name=branch.name,
                            code=branch.code,
                        )
                        for branch in branches
                    ],
                )
                if changed:
                    await create_audit_log(
                        session,
                        tenant_id=tenant.id,
                        user_id=identity.user_id,
                        action="workspace.updated.v1",
                        resource_type="workspace",
                        resource_id=str(tenant.id),
                        details={"workspace_slug": tenant.slug, "version": tenant.version},
                    )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=UPDATE_OPERATION,
                    request_hash=request_hash,
                    response_status=200,
                    response_payload=detail.model_dump(mode="json"),
                )
                return detail
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=UPDATE_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return WorkspaceDetail.model_validate(raced.response_payload)
            raise

    async def create_branch(
        self,
        *,
        identity: Identity,
        body: BranchCreateRequest,
        idempotency_key: str,
    ) -> BranchSummary:
        if identity.role not in {"owner", "admin"}:
            raise ForbiddenError("Only workspace owners and admins can manage branches")

        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            BRANCH_CREATE_OPERATION, str(identity.tenant_id), body.name, body.code
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=BRANCH_CREATE_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return BranchSummary.model_validate(replay.response_payload)

        try:
            async with self._session_factory() as session, session.begin():
                tenant = await self._repo.get_tenant_by_id(
                    session, identity.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._memberships.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                role = membership.role if membership is not None else identity.role
                status = membership.status if membership is not None else "active"
                if status != "active" or role not in {"owner", "admin"}:
                    raise ForbiddenError("Only workspace owners and admins can manage branches")
                await self._repo.set_tenant_context(session, tenant.id)
                existing = await self._repo.get_branch_by_code(
                    session, tenant_id=tenant.id, code=body.code
                )
                if existing is not None:
                    raise AppError(
                        ErrorCode.EXECUTION_CONFLICT,
                        "Branch code is already taken",
                        409,
                    )
                branch = await self._repo.create_branch(
                    session, tenant_id=tenant.id, name=body.name, code=body.code
                )
                summary = BranchSummary(
                    id=branch.id,
                    tenant_id=branch.tenant_id,
                    name=branch.name,
                    code=branch.code,
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    action="workspace.branch_created.v1",
                    resource_type="branch",
                    resource_id=str(branch.id),
                    details={"code": branch.code},
                )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=BRANCH_CREATE_OPERATION,
                    request_hash=request_hash,
                    response_status=201,
                    response_payload=summary.model_dump(mode="json"),
                )
                return summary
        except IntegrityError as exc:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=BRANCH_CREATE_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return BranchSummary.model_validate(raced.response_payload)
            async with tenant_session_scope(
                self._session_factory, identity.tenant_id
            ) as tenant_session:
                duplicate = await self._repo.get_branch_by_code(
                    tenant_session, tenant_id=identity.tenant_id, code=body.code
                )
            if duplicate is not None:
                raise AppError(
                    ErrorCode.EXECUTION_CONFLICT,
                    "Branch code is already taken",
                    409,
                ) from exc
            raise

    async def update_branch(
        self,
        *,
        identity: Identity,
        branch_id: uuid.UUID,
        body: BranchUpdateRequest,
        idempotency_key: str,
    ) -> BranchSummary:
        if identity.role not in {"owner", "admin"}:
            raise ForbiddenError("Only workspace owners and admins can manage branches")

        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            BRANCH_UPDATE_OPERATION,
            str(identity.tenant_id),
            str(branch_id),
            body.name,
            body.code,
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=BRANCH_UPDATE_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return BranchSummary.model_validate(replay.response_payload)

        try:
            async with self._session_factory() as session, session.begin():
                tenant = await self._repo.get_tenant_by_id(
                    session, identity.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._memberships.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                role = membership.role if membership is not None else identity.role
                status = membership.status if membership is not None else "active"
                if status != "active" or role not in {"owner", "admin"}:
                    raise ForbiddenError("Only workspace owners and admins can manage branches")
                await self._repo.set_tenant_context(session, tenant.id)
                branch = await self._repo.get_branch(
                    session, tenant_id=tenant.id, branch_id=branch_id, for_update=True
                )
                if branch is None:
                    raise NotFoundError(ErrorCode.NOT_FOUND, "Branch not found")
                changed = False
                if body.code is not None and body.code != branch.code:
                    duplicate = await self._repo.get_branch_by_code(
                        session, tenant_id=tenant.id, code=body.code
                    )
                    if duplicate is not None and duplicate.id != branch.id:
                        raise AppError(
                            ErrorCode.EXECUTION_CONFLICT,
                            "Branch code is already taken",
                            409,
                        )
                    branch.code = body.code
                    changed = True
                if body.name is not None and body.name != branch.name:
                    branch.name = body.name
                    changed = True
                if changed:
                    await session.flush()
                summary = BranchSummary(
                    id=branch.id,
                    tenant_id=branch.tenant_id,
                    name=branch.name,
                    code=branch.code,
                )
                if changed:
                    await create_audit_log(
                        session,
                        tenant_id=tenant.id,
                        user_id=identity.user_id,
                        action="workspace.branch_updated.v1",
                        resource_type="branch",
                        resource_id=str(branch.id),
                        details={"code": branch.code},
                    )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=BRANCH_UPDATE_OPERATION,
                    request_hash=request_hash,
                    response_status=200,
                    response_payload=summary.model_dump(mode="json"),
                )
                return summary
        except IntegrityError as exc:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=BRANCH_UPDATE_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return BranchSummary.model_validate(raced.response_payload)
            if body.code is not None:
                async with tenant_session_scope(
                    self._session_factory, identity.tenant_id
                ) as tenant_session:
                    existing = await self._repo.get_branch_by_code(
                        tenant_session, tenant_id=identity.tenant_id, code=body.code
                    )
                if existing is not None and existing.id != branch_id:
                    raise AppError(
                        ErrorCode.EXECUTION_CONFLICT,
                        "Branch code is already taken",
                        409,
                    ) from exc
            raise

    async def list_members(
        self, *, identity: Identity, limit: int, offset: int
    ) -> WorkspaceMemberListData:
        async with self._session_factory() as session:
            tenant = await self._repo.get_tenant_by_id(session, identity.tenant_id)
            if tenant is None or tenant.status != "active":
                raise WorkspaceUnavailableError()
            rows, total = await self._repo.list_workspace_members(
                session, tenant_id=tenant.id, limit=limit, offset=offset
            )
        items = [
            WorkspaceMemberSummary(
                id=membership.id,
                user_id=user.id,
                email=user.email,
                role=membership.role,
                status=membership.status,
                user_status=user.status,
            )
            for membership, user in rows
        ]
        return WorkspaceMemberListData(items=items, total=total, limit=limit, offset=offset)

    async def transfer_ownership(
        self,
        *,
        identity: Identity,
        body: OwnershipTransferRequest,
        idempotency_key: str,
    ) -> OwnershipTransferData:
        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            TRANSFER_OPERATION,
            str(identity.tenant_id),
            str(body.new_owner_user_id),
            body.expected_version,
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=TRANSFER_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return OwnershipTransferData.model_validate(replay.response_payload)

        if identity.role != "owner":
            raise ForbiddenError("Only the workspace owner can transfer ownership")
        if body.new_owner_user_id == identity.user_id:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                "New owner must be a different active member",
                422,
            )

        try:
            async with self._session_factory() as session, session.begin():
                tenant = await self._repo.get_tenant_by_id(
                    session, identity.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                if tenant.version != body.expected_version:
                    raise VersionConflictError()

                target_user = (
                    await session.execute(
                        select(User).where(User.id == body.new_owner_user_id).with_for_update()
                    )
                ).scalar_one_or_none()
                if target_user is None or target_user.status != "active":
                    raise WorkspaceUnavailableError(
                        "Target member is not an active member of this workspace",
                        status_code=403,
                    )

                ordered_ids = sorted([identity.user_id, body.new_owner_user_id], key=str)
                locked: dict[uuid.UUID, WorkspaceMembership | None] = {}
                for member_user_id in ordered_ids:
                    locked[member_user_id] = await self._repo.get_membership_for_update(
                        session, tenant_id=tenant.id, user_id=member_user_id
                    )

                caller_membership = locked[identity.user_id]
                if (
                    caller_membership is None
                    or caller_membership.status != "active"
                    or caller_membership.role != "owner"
                ):
                    raise ForbiddenError("Only the workspace owner can transfer ownership")

                target_membership = locked[body.new_owner_user_id]
                if target_membership is None or target_membership.status != "active":
                    raise WorkspaceUnavailableError(
                        "Target member is not an active member of this workspace",
                        status_code=403,
                    )

                target_membership.role = "owner"
                caller_membership.role = "admin"
                tenant.version += 1
                await session.flush()

                data = OwnershipTransferData(
                    workspace_id=tenant.id,
                    previous_owner_user_id=identity.user_id,
                    new_owner_user_id=body.new_owner_user_id,
                    version=tenant.version,
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    action="workspace.ownership_transferred.v1",
                    resource_type="workspace",
                    resource_id=str(tenant.id),
                    details={
                        "previous_owner_user_id": str(identity.user_id),
                        "new_owner_user_id": str(body.new_owner_user_id),
                        "version": tenant.version,
                    },
                )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=TRANSFER_OPERATION,
                    request_hash=request_hash,
                    response_status=200,
                    response_payload=data.model_dump(mode="json"),
                )
                return data
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=TRANSFER_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return OwnershipTransferData.model_validate(raced.response_payload)
            raise

    async def archive_current_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceArchiveRequest,
        idempotency_key: str,
    ) -> WorkspaceArchiveData:
        if identity.role != "owner":
            raise ForbiddenError("Only the workspace owner can archive the workspace")

        key = normalize_key(idempotency_key)
        request_hash = request_fingerprint(
            ARCHIVE_OPERATION, str(identity.tenant_id), body.expected_version
        )
        guard = self._guard()
        replay = await guard.replay(
            actor_user_id=identity.user_id,
            key=key,
            operation=ARCHIVE_OPERATION,
            request_hash=request_hash,
        )
        if replay is not None:
            return WorkspaceArchiveData.model_validate(replay.response_payload)

        now = datetime.now(UTC)
        try:
            async with self._session_factory() as session, session.begin():
                tenant = await self._repo.get_tenant_by_id(
                    session, identity.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._repo.get_membership_for_update(
                    session, tenant_id=tenant.id, user_id=identity.user_id
                )
                if membership is not None and (
                    membership.status != "active" or membership.role != "owner"
                ):
                    raise ForbiddenError("Only the workspace owner can archive the workspace")
                if tenant.version != body.expected_version:
                    raise VersionConflictError()

                tenant.status = "archived"
                tenant.version += 1
                revoked_sessions = await self._repo.revoke_tenant_sessions(
                    session,
                    tenant_id=tenant.id,
                    reason="workspace_archived",
                    revoked_at=now,
                )
                data = WorkspaceArchiveData(
                    workspace_id=tenant.id,
                    status="archived",
                    revoked_sessions=revoked_sessions,
                    version=tenant.version,
                )
                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=identity.user_id,
                    action="workspace.archived.v1",
                    resource_type="workspace",
                    resource_id=str(tenant.id),
                    details={
                        "revoked_sessions": revoked_sessions,
                        "version": tenant.version,
                    },
                )
                await guard.record(
                    session,
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=ARCHIVE_OPERATION,
                    request_hash=request_hash,
                    response_status=200,
                    response_payload=data.model_dump(mode="json"),
                )
                return data
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=ARCHIVE_OPERATION,
                request_hash=request_hash,
            )
            if raced is not None:
                return WorkspaceArchiveData.model_validate(raced.response_payload)
            raise
