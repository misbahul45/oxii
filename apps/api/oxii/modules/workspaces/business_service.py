from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal, cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    VersionConflictError,
    WorkspaceUnavailableError,
)
from oxii.core.security import Identity
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.business_schemas import (
    BusinessProfileData,
    BusinessProfileDetails,
    BusinessProfileUpdateRequest,
    BusinessProvisionData,
    BusinessProvisionRequest,
    BusinessStatus,
    ConflictStatus,
    ConflictType,
    IsolationAuditRequest,
    IsolationStatusData,
    OnboardingStatus,
    OwnershipConflictItem,
    OwnershipStatus,
)
from oxii.modules.workspaces.idempotency import (
    WorkspaceIdempotencyGuard,
    assert_matches,
    normalize_key,
    request_fingerprint,
)
from oxii.modules.workspaces.models import BusinessOwnership, BusinessOwnershipConflict
from oxii.modules.workspaces.repository import WorkspaceRepository
from oxii.modules.workspaces.schemas import Currency

PROVISION_OPERATION = "business_provision"
PROFILE_UPDATE_OPERATION = "business_profile_update"
ISOLATION_AUDIT_OPERATION = "business_isolation_audit"


def _as_currency(value: str | None) -> Currency:
    if value is None or value == "IDR":
        return "IDR"
    raise AppError(ErrorCode.VALIDATION_ERROR, "Unsupported workspace currency", 422)


def _to_business_status(raw: str) -> BusinessStatus:
    normalized = raw.strip().lower()
    if normalized == "active":
        return "ACTIVE"
    if normalized == "suspended":
        return "SUSPENDED"
    if normalized in {"archived", "closed"}:
        return "CLOSED"
    return "PROVISIONING"


def _to_conflict_item(conflict: BusinessOwnershipConflict) -> OwnershipConflictItem:
    return OwnershipConflictItem(
        id=conflict.id,
        user_id=conflict.user_id,
        conflict_type=cast(ConflictType, conflict.conflict_type),
        candidate_tenant_ids=list(conflict.candidate_tenant_ids),
        details=dict(conflict.details),
        status=cast(ConflictStatus, conflict.status),
        detected_at=conflict.detected_at,
        resolved_at=conflict.resolved_at,
    )


class BusinessService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        repo: WorkspaceRepository | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._repo = repo or WorkspaceRepository()
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    def _guard(self) -> WorkspaceIdempotencyGuard:
        return WorkspaceIdempotencyGuard(
            session_factory=self._session_factory,
            ttl_seconds=self._settings.auth_idempotency_ttl_seconds,
        )

    async def _build_profile_data(
        self, session: AsyncSession, ownership: BusinessOwnership
    ) -> BusinessProfileData:
        tenant = await self._repo.get_tenant_by_id(session, ownership.tenant_id)
        if tenant is None:
            raise WorkspaceUnavailableError()
        setting = await self._repo.get_setting_by_tenant_id(session, ownership.tenant_id)
        await self._ownership.set_tenant_context(session, ownership.tenant_id)
        profile = await self._repo.get_business_profile(session, ownership.tenant_id)
        return BusinessProfileData(
            business_id=ownership.tenant_id,
            owner_user_id=ownership.owner_user_id,
            business_name=tenant.name,
            business_category=ownership.business_category,
            details=BusinessProfileDetails(
                location=ownership.location,
                description=ownership.description,
                target_monthly_revenue=ownership.target_monthly_revenue,
            ),
            onboarding_status=cast(OnboardingStatus, ownership.onboarding_status),
            status=_to_business_status(tenant.status),
            ownership_status=cast(OwnershipStatus, ownership.ownership_status),
            currency=_as_currency(profile.currency if profile is not None else "IDR"),
            timezone=setting.timezone if setting is not None else "Asia/Jakarta",
            version=ownership.version,
            created_at=ownership.created_at,
            updated_at=ownership.updated_at,
        )

    async def get_business(self, *, identity: Identity) -> BusinessProfileData:
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=True
            )
            if classified.status != "verified" or classified.ownership is None:
                raise ForbiddenError(
                    "Business ownership is quarantined or unavailable for this account"
                )
            return await self._build_profile_data(session, classified.ownership)

    async def provision_or_resolve_business(
        self,
        *,
        identity: Identity,
        body: BusinessProvisionRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> BusinessProvisionData:
        key = normalize_key(idempotency_key)
        digest = request_fingerprint(
            PROVISION_OPERATION,
            body.business_name,
            body.business_category,
            body.timezone,
            body.currency,
        )
        guard = self._guard()
        try:
            async with self._session_factory() as session, session.begin():
                user = await self._ownership.lock_user(session, identity.user_id)
                if user is None or user.status != "active":
                    raise ForbiddenError("Account is inactive or unavailable")
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=user.id, persist=True
                )
                if classified.status == "quarantined":
                    raise ForbiddenError(
                        "Business ownership is quarantined due to conflicting legacy records"
                    )
                existing_idem = await guard.get(session, actor_user_id=user.id, key=key)
                if existing_idem is not None:
                    assert_matches(
                        existing_idem, operation=PROVISION_OPERATION, request_hash=digest
                    )
                    return BusinessProvisionData.model_validate(existing_idem.response_payload)

                created = False
                if classified.ownership is not None:
                    ownership = classified.ownership
                else:
                    slug = f"biz-{str(uuid.uuid4())[:12]}"
                    name = body.business_name or user.email.split("@", 1)[0]
                    tenant = await self._repo.create_tenant(
                        session, name=name, slug=slug, status="active"
                    )
                    user.tenant_id = tenant.id
                    await self._repo.create_setting(
                        session,
                        tenant_id=tenant.id,
                        timezone=body.timezone,
                        business_hours={},
                        version=1,
                    )
                    await self._ownership.set_tenant_context(session, tenant.id)
                    await self._repo.create_business_profile(
                        session,
                        tenant_id=tenant.id,
                        name=name,
                        currency=body.currency,
                    )
                    await self._ownership.upsert_copilot_settings_timezone(
                        session, tenant_id=tenant.id, timezone=body.timezone
                    )
                    await self._repo.create_membership(
                        session,
                        tenant_id=tenant.id,
                        user_id=user.id,
                        role=user.role,
                        status="active",
                    )
                    created_ownership = await self._ownership.create_ownership(
                        session,
                        tenant_id=tenant.id,
                        owner_user_id=user.id,
                        ownership_status="verified",
                        onboarding_status="CONFIRMED",
                        business_category=body.business_category,
                    )
                    if created_ownership is None:
                        raise ForbiddenError(
                            "Business ownership is quarantined due to conflicting legacy records"
                        )
                    ownership = created_ownership
                    created = True

                profile_data = await self._build_profile_data(session, ownership)
                await create_audit_log(
                    session,
                    tenant_id=ownership.tenant_id,
                    user_id=user.id,
                    action="business.verified.v1",
                    resource_type="business_ownership",
                    resource_id=str(ownership.tenant_id),
                    details={
                        "created": created,
                        "ownership_status": ownership.ownership_status,
                        "correlation_id": correlation_id,
                    },
                )
                result = BusinessProvisionData(
                    business_id=ownership.tenant_id,
                    owner_user_id=ownership.owner_user_id,
                    ownership_status=cast(OwnershipStatus, ownership.ownership_status),
                    onboarding_status=cast(OnboardingStatus, ownership.onboarding_status),
                    status=profile_data.status,
                    created=created,
                    profile=profile_data,
                )
                await guard.record(
                    session,
                    actor_user_id=user.id,
                    key=key,
                    operation=PROVISION_OPERATION,
                    request_hash=digest,
                    response_status=200,
                    response_payload=result.model_dump(mode="json"),
                )
                return result
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=PROVISION_OPERATION,
                request_hash=digest,
            )
            if raced is not None:
                return BusinessProvisionData.model_validate(raced.response_payload)
            raise

    async def save_profile(
        self,
        *,
        identity: Identity,
        body: BusinessProfileUpdateRequest,
        idempotency_key: str,
        correlation_id: str,
        onboarding: bool = False,
    ) -> BusinessProfileData:
        key = normalize_key(idempotency_key)
        operation = (
            ("onboarding_confirm" if body.confirm else "onboarding_draft")
            if onboarding
            else PROFILE_UPDATE_OPERATION
        )
        digest = request_fingerprint(
            operation,
            body.expected_version,
            body.business_name,
            body.business_category,
            body.location,
            body.description,
            body.target_monthly_revenue,
            body.currency,
            body.timezone,
            body.confirm,
        )
        guard = self._guard()
        try:
            async with self._session_factory() as session, session.begin():
                user = await self._ownership.lock_user(session, identity.user_id)
                if user is None or user.status != "active":
                    raise ForbiddenError("Account is inactive or unavailable")
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=user.id, persist=True
                )
                if classified.status != "verified" or classified.ownership is None:
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                existing_idem = await guard.get(session, actor_user_id=user.id, key=key)
                if existing_idem is not None:
                    assert_matches(existing_idem, operation=operation, request_hash=digest)
                    return BusinessProfileData.model_validate(existing_idem.response_payload)

                ownership = await self._ownership.get_ownership_by_owner(
                    session, user.id, for_update=True
                )
                if ownership is None or ownership.ownership_status != "verified":
                    raise ForbiddenError(
                        "Business ownership is quarantined or unavailable for this account"
                    )
                if ownership.version != body.expected_version:
                    raise VersionConflictError(
                        "Business profile was updated by another request "
                        f"(current version {ownership.version}); reload and retry"
                    )

                tenant = await self._repo.get_tenant_by_id(
                    session, ownership.tenant_id, for_update=True
                )
                if tenant is None or tenant.status != "active":
                    raise WorkspaceUnavailableError()
                setting = await self._repo.get_setting_by_tenant_id(
                    session, tenant.id, for_update=True
                )
                await self._ownership.set_tenant_context(session, tenant.id)
                profile = await self._repo.get_business_profile(session, tenant.id)

                now = datetime.now(UTC)
                if body.business_name is not None:
                    tenant.name = body.business_name
                if body.business_category is not None:
                    ownership.business_category = body.business_category
                if "location" in body.model_fields_set:
                    ownership.location = body.location
                if "description" in body.model_fields_set:
                    ownership.description = body.description
                if "target_monthly_revenue" in body.model_fields_set:
                    ownership.target_monthly_revenue = body.target_monthly_revenue
                ownership.onboarding_status = "CONFIRMED" if body.confirm else "IN_PROGRESS"
                ownership.version += 1
                ownership.updated_at = now
                tenant.version += 1

                resolved_timezone = (
                    body.timezone
                    if body.timezone is not None
                    else (setting.timezone if setting is not None else "Asia/Jakarta")
                )
                if setting is None:
                    await self._repo.create_setting(
                        session,
                        tenant_id=tenant.id,
                        timezone=resolved_timezone,
                        business_hours={},
                        version=tenant.version,
                    )
                else:
                    setting.timezone = resolved_timezone
                    setting.version += 1

                resolved_currency = body.currency or (
                    profile.currency if profile is not None else "IDR"
                )
                if profile is None:
                    await self._repo.create_business_profile(
                        session,
                        tenant_id=tenant.id,
                        name=tenant.name,
                        currency=resolved_currency,
                    )
                else:
                    profile.name = tenant.name
                    profile.currency = resolved_currency

                await self._ownership.upsert_copilot_settings_timezone(
                    session, tenant_id=tenant.id, timezone=resolved_timezone
                )

                await create_audit_log(
                    session,
                    tenant_id=tenant.id,
                    user_id=user.id,
                    action="profile.verified.v1",
                    resource_type="business_ownership",
                    resource_id=str(tenant.id),
                    details={
                        "version": ownership.version,
                        "timezone": resolved_timezone,
                        "onboarding_status": ownership.onboarding_status,
                        "correlation_id": correlation_id,
                    },
                )
                if onboarding:
                    await create_audit_log(
                        session,
                        tenant_id=tenant.id,
                        user_id=user.id,
                        action="onboarding.confirmed.v1"
                        if body.confirm
                        else "onboarding.profile_saved.v1",
                        resource_type="business_ownership",
                        resource_id=str(tenant.id),
                        details={"version": ownership.version, "correlation_id": correlation_id},
                    )
                data = await self._build_profile_data(session, ownership)
                await guard.record(
                    session,
                    actor_user_id=user.id,
                    key=key,
                    operation=operation,
                    request_hash=digest,
                    response_status=200,
                    response_payload=data.model_dump(mode="json"),
                )
                return data
        except IntegrityError:
            raced = await guard.resolve_race(
                actor_user_id=identity.user_id,
                key=key,
                operation=operation,
                request_hash=digest,
            )
            if raced is not None:
                return BusinessProfileData.model_validate(raced.response_payload)
            raise

    async def get_isolation_status(self, *, identity: Identity) -> IsolationStatusData:
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=False
            )
            conflicts = await self._ownership.list_user_conflicts(session, identity.user_id)
            rls_count = await self._ownership.count_rls_policies(session)
            orders_count = 0
            tx_count = 0
            business_id: uuid.UUID | None = None
            if classified.status == "verified" and classified.candidate_tenant_ids:
                business_id = uuid.UUID(classified.candidate_tenant_ids[0])
                orders_count, tx_count = await self._ownership.count_historical_records(
                    session, tenant_id=business_id
                )
            return IsolationStatusData(
                user_id=identity.user_id,
                business_id=business_id,
                ownership_status=cast(
                    Literal["verified", "quarantined", "unprovisioned"], classified.status
                ),
                rls_tables_active=rls_count,
                historical_orders_count=orders_count,
                historical_transactions_count=tx_count,
                conflicts=[_to_conflict_item(item) for item in conflicts],
                checked_at=datetime.now(UTC),
            )

    async def run_isolation_audit(
        self,
        *,
        identity: Identity,
        body: IsolationAuditRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> IsolationStatusData:
        key = normalize_key(idempotency_key)
        digest = request_fingerprint(ISOLATION_AUDIT_OPERATION, body.dry_run)
        guard = self._guard()
        async with self._session_factory() as session, session.begin():
            user = await self._ownership.lock_user(session, identity.user_id)
            if user is None or user.status != "active":
                raise ForbiddenError("Account is inactive or unavailable")
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=user.id, persist=not body.dry_run
            )
            existing_idem = await guard.get(session, actor_user_id=user.id, key=key)
            if existing_idem is not None:
                assert_matches(
                    existing_idem, operation=ISOLATION_AUDIT_OPERATION, request_hash=digest
                )
                cached = IsolationStatusData.model_validate(existing_idem.response_payload)
                if cached.ownership_status == classified.status and classified.status == "verified":
                    return cached

            conflicts = await self._ownership.list_user_conflicts(session, user.id)
            rls_count = await self._ownership.count_rls_policies(session)
            orders_count = 0
            tx_count = 0
            business_id: uuid.UUID | None = None
            if classified.status == "verified" and classified.candidate_tenant_ids:
                business_id = uuid.UUID(classified.candidate_tenant_ids[0])
                orders_count, tx_count = await self._ownership.count_historical_records(
                    session, tenant_id=business_id
                )
            if business_id is not None:
                await create_audit_log(
                    session,
                    tenant_id=business_id,
                    user_id=user.id,
                    action="isolation.verified.v1",
                    resource_type="business_ownership",
                    resource_id=str(business_id),
                    details={
                        "ownership_status": classified.status,
                        "dry_run": body.dry_run,
                        "conflict_count": len(conflicts),
                        "rls_tables_active": rls_count,
                        "correlation_id": correlation_id,
                    },
                )
            data = IsolationStatusData(
                user_id=user.id,
                business_id=business_id,
                ownership_status=cast(
                    Literal["verified", "quarantined", "unprovisioned"], classified.status
                ),
                rls_tables_active=rls_count,
                historical_orders_count=orders_count,
                historical_transactions_count=tx_count,
                conflicts=[_to_conflict_item(item) for item in conflicts],
                checked_at=datetime.now(UTC),
            )
            if existing_idem is not None:
                existing_idem.response_payload = data.model_dump(mode="json")
                existing_idem.response_status = 200
                await session.flush()
            else:
                await guard.record(
                    session,
                    actor_user_id=user.id,
                    key=key,
                    operation=ISOLATION_AUDIT_OPERATION,
                    request_hash=digest,
                    response_status=200,
                    response_payload=data.model_dump(mode="json"),
                )
            return data
