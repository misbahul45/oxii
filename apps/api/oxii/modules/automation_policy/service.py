from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    IdempotencyConflictError,
    NotFoundError,
    VersionConflictError,
)
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.automation_policy.domain import (
    DEFAULT_POLICY_KEY,
    POLICY_ACTIVATED_EVENT,
    POLICY_ACTIVE_EVENT,
    POLICY_DRAFT_EVENT,
    PolicyStatus,
    can_activate_revision,
    compute_request_hash,
    is_authorized_policy_role,
    is_unique_violation,
    normalize_currency,
    normalize_idempotency_key,
    normalize_policy_key,
    normalize_reason,
    reject_nul_bytes,
    validate_policy_thresholds,
)
from oxii.modules.automation_policy.models import AutomationPolicy, PolicyVersion
from oxii.modules.automation_policy.repository import AutomationPolicyRepository
from oxii.modules.automation_policy.schemas import (
    ActivatePolicyRevisionRequest,
    AutomationPolicyOverviewData,
    CreatePolicyRequest,
    CurrencyLiteral,
    PolicyMutationData,
    PolicyRequestLookupData,
    PolicyStatusLiteral,
    PolicySummaryData,
    PolicyVersionData,
)
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository

CREATE_POLICY_OPERATION = "automation_policy_request"
ACTIVATE_REVISION_OPERATION = "automation_policy_activate"
OWNER_DENIED_MESSAGE = "Requester is not an authorized workspace policy owner"


def _to_policy_summary(policy: AutomationPolicy) -> PolicySummaryData:
    return PolicySummaryData(
        id=policy.id,
        tenant_id=policy.tenant_id,
        policy_key=policy.policy_key,
        name=policy.name,
        active_version_id=policy.active_version_id,
        version=policy.version,
        created_at=policy.created_at,
        updated_at=policy.updated_at,
    )


def _to_version_data(version: PolicyVersion) -> PolicyVersionData:
    return PolicyVersionData(
        id=version.id,
        tenant_id=version.tenant_id,
        policy_id=version.policy_id,
        revision_number=version.revision_number,
        status=cast(PolicyStatusLiteral, version.status),
        spending_limit_amount=version.spending_limit_amount,
        currency=cast(CurrencyLiteral, version.currency),
        requires_approval_above=version.requires_approval_above,
        max_actions_per_day=version.max_actions_per_day,
        emergency_stop=version.emergency_stop,
        reason=version.reason,
        event_name=version.event_name,
        correlation_id=version.correlation_id,
        activation_correlation_id=version.activation_correlation_id,
        created_by_user_id=version.created_by_user_id,
        activated_by_user_id=version.activated_by_user_id,
        activated_at=version.activated_at,
        superseded_at=version.superseded_at,
        created_at=version.created_at,
    )


class AutomationPolicyService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        repo: AutomationPolicyRepository | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._repo = repo or AutomationPolicyRepository()
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    async def _resolve_verified_business(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        persist: bool,
    ) -> tuple[uuid.UUID, str]:
        if not is_authorized_policy_role(identity.role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        user = await session.get(User, identity.user_id)
        if user is None or user.status != "active" or user.role.strip() == "ADMIN":
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        classified = await self._ownership.classify_and_sync_ownership(
            session, user_id=identity.user_id, persist=persist
        )
        if classified.status != "verified" or not classified.candidate_tenant_ids:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        target_tenant_id = (
            classified.ownership.tenant_id
            if classified.ownership is not None
            else uuid.UUID(classified.candidate_tenant_ids[0])
        )
        if target_tenant_id != identity.tenant_id:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        tenant = await session.get(Tenant, target_tenant_id)
        if tenant is None or tenant.status != "active":
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        await self._ownership.set_tenant_context(session, target_tenant_id)
        membership = await self._repo.get_membership(
            session, tenant_id=target_tenant_id, user_id=identity.user_id
        )
        if membership is not None:
            if membership.status != "active":
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            role = membership.role
        else:
            if user.tenant_id != target_tenant_id:
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            role = user.role
        if not is_authorized_policy_role(role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id, role

    async def _classify_and_commit_ownership(self, *, identity: Identity) -> uuid.UUID:
        if not is_authorized_policy_role(identity.role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        async with self._session_factory() as session, session.begin():
            user = await session.get(User, identity.user_id)
            if user is None or user.status != "active" or user.role.strip() == "ADMIN":
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=True
            )
        if classified.status != "verified" or not classified.candidate_tenant_ids:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        target_tenant_id = (
            classified.ownership.tenant_id
            if classified.ownership is not None
            else uuid.UUID(classified.candidate_tenant_ids[0])
        )
        if target_tenant_id != identity.tenant_id:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id

    async def get_overview(
        self,
        *,
        identity: Identity,
        policy_key: str = DEFAULT_POLICY_KEY,
        limit: int = 20,
        offset: int = 0,
    ) -> AutomationPolicyOverviewData:
        bounded_limit = max(1, min(limit, 100))
        bounded_offset = max(0, offset)
        async with self._session_factory() as session, session.begin():
            target_tenant_id, role = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            normalized_key = normalize_policy_key(policy_key)
            policy = await self._repo.get_policy_by_key(
                session, tenant_id=target_tenant_id, policy_key=normalized_key
            )
            if policy is None:
                return AutomationPolicyOverviewData(
                    tenant_id=target_tenant_id,
                    actor_role=role,
                    can_manage_policy=True,
                    policy=None,
                    active_version=None,
                    items=[],
                    total=0,
                    limit=bounded_limit,
                    offset=bounded_offset,
                )
            active = await self._repo.get_active_version(
                session, tenant_id=target_tenant_id, policy_id=policy.id
            )
            versions, total = await self._repo.list_versions(
                session,
                tenant_id=target_tenant_id,
                policy_id=policy.id,
                limit=bounded_limit,
                offset=bounded_offset,
            )
        return AutomationPolicyOverviewData(
            tenant_id=target_tenant_id,
            actor_role=role,
            can_manage_policy=True,
            policy=_to_policy_summary(policy),
            active_version=_to_version_data(active) if active is not None else None,
            items=[_to_version_data(item) for item in versions],
            total=total,
            limit=bounded_limit,
            offset=bounded_offset,
        )

    async def lookup_request(
        self,
        *,
        identity: Identity,
        request_id: str,
    ) -> PolicyRequestLookupData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            cleaned = reject_nul_bytes(request_id, "request_id").strip()
            if not cleaned or len(cleaned) > 128:
                raise AppError(ErrorCode.VALIDATION_ERROR, "Request ID must be non-empty", 422)
            version = await self._repo.get_version_by_correlation(
                session, tenant_id=target_tenant_id, correlation_id=cleaned
            )
        if version is None:
            return PolicyRequestLookupData(found=False, revision=None)
        return PolicyRequestLookupData(found=True, revision=_to_version_data(version))

    async def create_policy_request(
        self,
        *,
        identity: Identity,
        body: CreatePolicyRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> PolicyMutationData:
        await self._classify_and_commit_ownership(identity=identity)

        key = normalize_idempotency_key(idempotency_key)
        policy_key = normalize_policy_key(body.policy_key)
        currency = normalize_currency(body.currency)
        reason = normalize_reason(body.reason)
        name = reject_nul_bytes(body.name, "name").strip()
        if not name:
            raise AppError(ErrorCode.VALIDATION_ERROR, "Policy name must be non-empty", 422)
        limit_amount, threshold_amount, max_actions = validate_policy_thresholds(
            spending_limit_amount=body.spending_limit_amount,
            requires_approval_above=body.requires_approval_above,
            max_actions_per_day=body.max_actions_per_day,
        )
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        digest = compute_request_hash(
            CREATE_POLICY_OPERATION,
            policy_key,
            name,
            str(limit_amount),
            str(threshold_amount),
            currency,
            max_actions,
            body.emergency_stop,
            body.activate_immediately,
            body.expected_version,
            reason,
        )

        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                now = datetime.now(UTC)
                existing_idem = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=CREATE_POLICY_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    replayed = PolicyMutationData.model_validate(existing_idem.response_body)
                    return replayed.model_copy(update={"replayed": True})

                policy = await self._repo.get_policy_by_key(
                    session,
                    tenant_id=target_tenant_id,
                    policy_key=policy_key,
                    for_update=True,
                )
                is_new_policy = policy is None
                if policy is None:
                    if body.expected_version is not None and body.expected_version != 1:
                        raise VersionConflictError(
                            "Policy has not been created yet; reload and retry"
                        )
                    policy = await self._repo.create_policy(
                        session,
                        tenant_id=target_tenant_id,
                        policy_key=policy_key,
                        name=name,
                        created_by_user_id=identity.user_id,
                        now=now,
                    )
                else:
                    if body.expected_version is None:
                        raise VersionConflictError(
                            "expected_version is required when updating an existing policy"
                        )
                    if policy.version != body.expected_version:
                        raise VersionConflictError(
                            "Policy was updated by another request "
                            f"(current version {policy.version}); reload and retry"
                        )
                    policy.name = name

                previous_active_id: uuid.UUID | None = None
                if body.activate_immediately:
                    current_active = await self._repo.get_active_version(
                        session,
                        tenant_id=target_tenant_id,
                        policy_id=policy.id,
                        for_update=True,
                    )
                    if current_active is not None:
                        previous_active_id = current_active.id
                        current_active.status = PolicyStatus.SUPERSEDED.value
                        current_active.superseded_at = now
                        current_active.updated_at = now
                        await session.flush()

                revision_number = await self._repo.get_next_revision_number(
                    session, tenant_id=target_tenant_id, policy_id=policy.id
                )
                status_val = (
                    PolicyStatus.ACTIVE.value
                    if body.activate_immediately
                    else PolicyStatus.DRAFT.value
                )
                event_name = (
                    POLICY_ACTIVE_EVENT if body.activate_immediately else POLICY_DRAFT_EVENT
                )
                revision = await self._repo.create_version(
                    session,
                    tenant_id=target_tenant_id,
                    policy_id=policy.id,
                    revision_number=revision_number,
                    status=status_val,
                    spending_limit_amount=limit_amount,
                    currency=currency,
                    requires_approval_above=threshold_amount,
                    max_actions_per_day=max_actions,
                    emergency_stop=body.emergency_stop,
                    reason=reason,
                    event_name=event_name,
                    correlation_id=cleaned_correlation,
                    created_by_user_id=identity.user_id,
                    activated_by_user_id=identity.user_id if body.activate_immediately else None,
                    activated_at=now if body.activate_immediately else None,
                    now=now,
                )
                if body.activate_immediately:
                    policy.active_version_id = revision.id
                if not is_new_policy:
                    policy.version += 1
                policy.updated_at = now
                await session.flush()

                await create_audit_log(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    action=event_name,
                    resource_type="policy_version",
                    resource_id=str(revision.id),
                    details={
                        "policy_id": str(policy.id),
                        "policy_key": policy.policy_key,
                        "revision_number": revision.revision_number,
                        "status": revision.status,
                        "previous_active_version_id": (
                            str(previous_active_id) if previous_active_id else None
                        ),
                        "actor_role": role,
                        "correlation_id": cleaned_correlation,
                    },
                )

                response_data = PolicyMutationData(
                    policy=_to_policy_summary(policy),
                    revision=_to_version_data(revision),
                    previous_active_version_id=previous_active_id,
                    event_name=event_name,
                    correlation_id=cleaned_correlation,
                    replayed=False,
                )
                await self._repo.save_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=CREATE_POLICY_OPERATION,
                    idempotency_key=key,
                    request_hash=digest,
                    response_status=200,
                    response_body=response_data.model_dump(mode="json"),
                    created_at=now,
                )
                return response_data
        except IntegrityError as exc:
            if not is_unique_violation(exc):
                raise
            return await self._recover_idempotency_or_conflict(
                identity=identity,
                operation=CREATE_POLICY_OPERATION,
                idempotency_key=key,
                digest=digest,
                exc=exc,
            )

    async def activate_policy_revision(
        self,
        *,
        identity: Identity,
        policy_id: uuid.UUID,
        body: ActivatePolicyRevisionRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> PolicyMutationData:
        await self._classify_and_commit_ownership(identity=identity)

        key = normalize_idempotency_key(idempotency_key)
        reason = normalize_reason(body.reason)
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        digest = compute_request_hash(
            ACTIVATE_REVISION_OPERATION,
            str(policy_id),
            str(body.revision_id),
            body.expected_version,
            reason,
        )

        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                now = datetime.now(UTC)
                existing_idem = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=ACTIVATE_REVISION_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    replayed = PolicyMutationData.model_validate(existing_idem.response_body)
                    return replayed.model_copy(update={"replayed": True})

                policy = await self._repo.get_policy_by_id(
                    session,
                    tenant_id=target_tenant_id,
                    policy_id=policy_id,
                    for_update=True,
                )
                if policy is None:
                    raise NotFoundError(ErrorCode.NOT_FOUND, "Automation policy not found")

                if policy.version != body.expected_version:
                    raise VersionConflictError(
                        "Policy was updated by another request "
                        f"(current version {policy.version}); reload and retry"
                    )

                target_revision = await self._repo.get_version_by_id(
                    session,
                    tenant_id=target_tenant_id,
                    policy_id=policy.id,
                    revision_id=body.revision_id,
                    for_update=True,
                )
                if target_revision is None:
                    raise NotFoundError(ErrorCode.NOT_FOUND, "Policy revision not found")
                if not can_activate_revision(target_revision.status):
                    raise AppError(
                        ErrorCode.VALIDATION_ERROR,
                        "Only draft or paused policy revisions can be activated",
                        422,
                    )

                current_active = await self._repo.get_active_version(
                    session,
                    tenant_id=target_tenant_id,
                    policy_id=policy.id,
                    for_update=True,
                )
                previous_active_id: uuid.UUID | None = None
                if current_active is not None and current_active.id != target_revision.id:
                    previous_active_id = current_active.id
                    current_active.status = PolicyStatus.SUPERSEDED.value
                    current_active.superseded_at = now
                    current_active.updated_at = now
                    await session.flush()

                target_revision.status = PolicyStatus.ACTIVE.value
                target_revision.activation_correlation_id = cleaned_correlation
                target_revision.activated_by_user_id = identity.user_id
                target_revision.activated_at = now
                target_revision.updated_at = now

                policy.active_version_id = target_revision.id
                policy.version += 1
                policy.updated_at = now
                await session.flush()

                await create_audit_log(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    action=POLICY_ACTIVATED_EVENT,
                    resource_type="policy_version",
                    resource_id=str(target_revision.id),
                    details={
                        "policy_id": str(policy.id),
                        "policy_key": policy.policy_key,
                        "revision_number": target_revision.revision_number,
                        "draft_correlation_id": target_revision.correlation_id,
                        "activation_reason": reason,
                        "previous_active_version_id": (
                            str(previous_active_id) if previous_active_id else None
                        ),
                        "actor_role": role,
                        "correlation_id": cleaned_correlation,
                    },
                )

                response_data = PolicyMutationData(
                    policy=_to_policy_summary(policy),
                    revision=_to_version_data(target_revision),
                    previous_active_version_id=previous_active_id,
                    event_name=POLICY_ACTIVATED_EVENT,
                    correlation_id=cleaned_correlation,
                    replayed=False,
                )
                await self._repo.save_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=ACTIVATE_REVISION_OPERATION,
                    idempotency_key=key,
                    request_hash=digest,
                    response_status=200,
                    response_body=response_data.model_dump(mode="json"),
                    created_at=now,
                )
                return response_data
        except IntegrityError as exc:
            if not is_unique_violation(exc):
                raise
            return await self._recover_idempotency_or_conflict(
                identity=identity,
                operation=ACTIVATE_REVISION_OPERATION,
                idempotency_key=key,
                digest=digest,
                exc=exc,
            )

    async def _recover_idempotency_or_conflict(
        self,
        *,
        identity: Identity,
        operation: str,
        idempotency_key: str,
        digest: str,
        exc: IntegrityError,
    ) -> PolicyMutationData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            existing = await self._repo.get_idempotency(
                session,
                tenant_id=target_tenant_id,
                operation=operation,
                idempotency_key=idempotency_key,
            )
        if existing is not None:
            if existing.request_hash != digest:
                raise IdempotencyConflictError() from exc
            replayed = PolicyMutationData.model_validate(existing.response_body)
            return replayed.model_copy(update={"replayed": True})
        raise VersionConflictError(
            "Policy was updated by another request; reload and retry"
        ) from exc
