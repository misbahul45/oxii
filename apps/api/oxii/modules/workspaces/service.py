from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.database import tenant_session_scope
from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    NotFoundError,
    VersionConflictError,
    WorkspaceUnavailableError,
)
from oxii.core.security import Identity
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.workspaces.business_repository import (
    BusinessOwnershipRepository,
    is_owner_role,
)
from oxii.modules.workspaces.idempotency import (
    WorkspaceIdempotencyGuard,
    assert_matches,
    normalize_key,
    request_fingerprint,
)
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
    WorkspaceSelectRequest,
    WorkspaceSessionData,
    WorkspaceSummary,
    WorkspaceSwitchRequest,
    WorkspaceUpdateRequest,
)

UPDATE_OPERATION = "workspace_update"
BRANCH_CREATE_OPERATION = "branch_create"
BRANCH_UPDATE_OPERATION = "branch_update"
ARCHIVE_OPERATION = "workspace_archive"
RETIRED_MULTI_WORKSPACE_MESSAGE = (
    "Multi-workspace selection, switching, and team membership are retired in single-business mode"
)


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
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._repo = repo or WorkspaceRepository()
        self._memberships: WorkspaceMembershipPort = memberships or self._repo
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    def _guard(self) -> WorkspaceIdempotencyGuard:
        return WorkspaceIdempotencyGuard(
            session_factory=self._session_factory,
            ttl_seconds=self._settings.auth_idempotency_ttl_seconds,
        )

    async def select_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceSelectRequest,
        idempotency_key: str,
    ) -> WorkspaceSessionData:
        raise WorkspaceUnavailableError(RETIRED_MULTI_WORKSPACE_MESSAGE, status_code=410)

    async def switch_workspace(
        self,
        *,
        identity: Identity,
        workspace_id: uuid.UUID,
        body: WorkspaceSwitchRequest,
        idempotency_key: str,
    ) -> WorkspaceSessionData:
        raise WorkspaceUnavailableError(RETIRED_MULTI_WORKSPACE_MESSAGE, status_code=410)

    async def list_workspaces(
        self, *, identity: Identity, limit: int, offset: int
    ) -> WorkspaceListData:
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=True
            )
            if classified.status != "verified" or classified.ownership is None:
                return WorkspaceListData(items=[], total=0, limit=limit, offset=offset)
            tenant = await self._repo.get_tenant_by_id(session, classified.ownership.tenant_id)
            if tenant is None or tenant.status != "active":
                return WorkspaceListData(items=[], total=0, limit=limit, offset=offset)
            summary = WorkspaceSummary(
                id=tenant.id,
                name=tenant.name,
                slug=tenant.slug,
                status=tenant.status,
                version=tenant.version,
                membership_role=identity.role,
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
        raise WorkspaceUnavailableError(RETIRED_MULTI_WORKSPACE_MESSAGE, status_code=410)

    async def get_current_workspace(self, *, identity: Identity) -> WorkspaceDetail:
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=True
            )
            if classified.status != "verified" or classified.ownership is None:
                raise WorkspaceUnavailableError()
            tenant = await self._repo.get_tenant_by_id(session, classified.ownership.tenant_id)
            if tenant is None or tenant.status != "active":
                raise WorkspaceUnavailableError()
            setting = await self._repo.get_setting_by_tenant_id(session, tenant.id)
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
                membership_role=identity.role,
                membership_status="active",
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
        if not is_owner_role(identity.role):
            raise ForbiddenError("Only the business owner can update business settings")

        key = normalize_key(idempotency_key)
        guard = self._guard()
        request_hash = ""

        try:
            async with self._session_factory() as session, session.begin():
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=identity.user_id, persist=True
                )
                if classified.status != "verified" or classified.ownership is None:
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                target_tenant_id = classified.ownership.tenant_id
                request_hash = request_fingerprint(
                    UPDATE_OPERATION,
                    str(target_tenant_id),
                    body.expected_version,
                    body.name,
                    body.currency,
                    body.timezone,
                    body.business_hours,
                )
                existing_idem = await guard.get(session, actor_user_id=identity.user_id, key=key)
                if existing_idem is not None:
                    assert_matches(
                        existing_idem, operation=UPDATE_OPERATION, request_hash=request_hash
                    )
                    cached = WorkspaceDetail.model_validate(existing_idem.response_payload)
                    return cached.model_copy(update={"membership_role": identity.role})

                tenant = await self._repo.get_tenant_by_id(
                    session, target_tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                status = "active"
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

                    await self._ownership.upsert_copilot_settings_timezone(
                        session,
                        tenant_id=tenant.id,
                        timezone=setting.timezone,
                    )
                    ownership = await self._ownership.get_ownership_by_tenant(
                        session, tenant.id, for_update=True
                    )
                    if ownership is not None:
                        ownership.version += 1
                        ownership.updated_at = datetime.now(UTC)

                branches = await self._repo.list_branches(session, tenant.id)
                detail = WorkspaceDetail(
                    id=tenant.id,
                    tenant_id=tenant.id,
                    name=tenant.name,
                    slug=tenant.slug,
                    workspace_slug=tenant.slug,
                    status=tenant.status,
                    version=tenant.version,
                    membership_role=identity.role,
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
            if request_hash:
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
        if not is_owner_role(identity.role):
            raise ForbiddenError("Only the business owner can manage branches")

        key = normalize_key(idempotency_key)
        guard = self._guard()
        request_hash = ""
        resolved_tenant_id: uuid.UUID | None = None

        try:
            async with self._session_factory() as session, session.begin():
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=identity.user_id, persist=True
                )
                if classified.status != "verified" or classified.ownership is None:
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                target_tenant_id = classified.ownership.tenant_id
                resolved_tenant_id = target_tenant_id
                request_hash = request_fingerprint(
                    BRANCH_CREATE_OPERATION, str(target_tenant_id), body.name, body.code
                )
                existing_idem = await guard.get(session, actor_user_id=identity.user_id, key=key)
                if existing_idem is not None:
                    assert_matches(
                        existing_idem,
                        operation=BRANCH_CREATE_OPERATION,
                        request_hash=request_hash,
                    )
                    return BranchSummary.model_validate(existing_idem.response_payload)

                tenant = await self._repo.get_tenant_by_id(
                    session, target_tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._memberships.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                if membership is not None and (
                    membership.status != "active" or not is_owner_role(membership.role)
                ):
                    raise ForbiddenError("Only the business owner can manage branches")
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
            if request_hash:
                raced = await guard.resolve_race(
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=BRANCH_CREATE_OPERATION,
                    request_hash=request_hash,
                )
                if raced is not None:
                    return BranchSummary.model_validate(raced.response_payload)
            if resolved_tenant_id is not None:
                async with tenant_session_scope(
                    self._session_factory, resolved_tenant_id
                ) as tenant_session:
                    duplicate = await self._repo.get_branch_by_code(
                        tenant_session, tenant_id=resolved_tenant_id, code=body.code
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
        if not is_owner_role(identity.role):
            raise ForbiddenError("Only the business owner can manage branches")

        key = normalize_key(idempotency_key)
        guard = self._guard()
        request_hash = ""
        resolved_tenant_id: uuid.UUID | None = None

        try:
            async with self._session_factory() as session, session.begin():
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=identity.user_id, persist=True
                )
                if classified.status != "verified" or classified.ownership is None:
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                target_tenant_id = classified.ownership.tenant_id
                resolved_tenant_id = target_tenant_id
                request_hash = request_fingerprint(
                    BRANCH_UPDATE_OPERATION,
                    str(target_tenant_id),
                    str(branch_id),
                    body.name,
                    body.code,
                )
                existing_idem = await guard.get(session, actor_user_id=identity.user_id, key=key)
                if existing_idem is not None:
                    assert_matches(
                        existing_idem,
                        operation=BRANCH_UPDATE_OPERATION,
                        request_hash=request_hash,
                    )
                    return BranchSummary.model_validate(existing_idem.response_payload)

                tenant = await self._repo.get_tenant_by_id(
                    session, target_tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._memberships.get_membership(
                    session, user_id=identity.user_id, tenant_id=tenant.id
                )
                if membership is not None and (
                    membership.status != "active" or not is_owner_role(membership.role)
                ):
                    raise ForbiddenError("Only the business owner can manage branches")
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
            if request_hash:
                raced = await guard.resolve_race(
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=BRANCH_UPDATE_OPERATION,
                    request_hash=request_hash,
                )
                if raced is not None:
                    return BranchSummary.model_validate(raced.response_payload)
            if body.code is not None and resolved_tenant_id is not None:
                async with tenant_session_scope(
                    self._session_factory, resolved_tenant_id
                ) as tenant_session:
                    existing = await self._repo.get_branch_by_code(
                        tenant_session, tenant_id=resolved_tenant_id, code=body.code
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
        raise WorkspaceUnavailableError(RETIRED_MULTI_WORKSPACE_MESSAGE, status_code=410)

    async def transfer_ownership(
        self,
        *,
        identity: Identity,
        body: OwnershipTransferRequest,
        idempotency_key: str,
    ) -> OwnershipTransferData:
        raise WorkspaceUnavailableError(RETIRED_MULTI_WORKSPACE_MESSAGE, status_code=410)

    async def archive_current_workspace(
        self,
        *,
        identity: Identity,
        body: WorkspaceArchiveRequest,
        idempotency_key: str,
    ) -> WorkspaceArchiveData:
        if not is_owner_role(identity.role):
            raise ForbiddenError("Only the business owner can archive the business")

        key = normalize_key(idempotency_key)
        guard = self._guard()
        request_hash = ""
        now = datetime.now(UTC)

        try:
            async with self._session_factory() as session, session.begin():
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=identity.user_id, persist=True
                )
                if classified.status != "verified" or classified.ownership is None:
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                target_tenant_id = classified.ownership.tenant_id
                request_hash = request_fingerprint(
                    ARCHIVE_OPERATION, str(target_tenant_id), body.expected_version
                )
                existing_idem = await guard.get(session, actor_user_id=identity.user_id, key=key)
                if existing_idem is not None:
                    assert_matches(
                        existing_idem, operation=ARCHIVE_OPERATION, request_hash=request_hash
                    )
                    return WorkspaceArchiveData.model_validate(existing_idem.response_payload)

                tenant = await self._repo.get_tenant_by_id(
                    session, target_tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                membership = await self._repo.get_membership_for_update(
                    session, tenant_id=tenant.id, user_id=identity.user_id
                )
                if membership is not None and (
                    membership.status != "active" or not is_owner_role(membership.role)
                ):
                    raise ForbiddenError("Only the business owner can archive the business")
                if tenant.version != body.expected_version:
                    raise VersionConflictError()

                tenant.status = "archived"
                tenant.version += 1
                ownership = await self._ownership.get_ownership_by_tenant(
                    session, tenant.id, for_update=True
                )
                if ownership is not None:
                    ownership.version += 1
                    ownership.updated_at = now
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
            if request_hash:
                raced = await guard.resolve_race(
                    actor_user_id=identity.user_id,
                    key=key,
                    operation=ARCHIVE_OPERATION,
                    request_hash=request_hash,
                )
                if raced is not None:
                    return WorkspaceArchiveData.model_validate(raced.response_payload)
            raise
