from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    IdempotencyConflictError,
    VersionConflictError,
)
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.settings_security.domain import (
    DEFAULT_POLICY_VERSION,
    GRANT_EVENT,
    PURPOSE_CATALOG,
    ConsentDecision,
    ConsentPurpose,
    PurposeSpec,
    is_authorized_consent_role,
    resolve_purpose,
)
from oxii.modules.settings_security.models import ConsentRecord
from oxii.modules.settings_security.ports import ConsentEnforcementPort, SqlConsentEnforcementGate
from oxii.modules.settings_security.repository import SettingsSecurityRepository
from oxii.modules.settings_security.schemas import (
    ConsentDecisionLiteral,
    ConsentEnforcementData,
    ConsentHistoryItemData,
    ConsentItemData,
    ConsentMutationData,
    ConsentOverviewData,
    ConsentRequestLookupData,
    GrantConsentRequest,
    RevokeAiConsentRequest,
    RevokeConsentRequest,
)
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository

MAX_IDEMPOTENCY_KEY_LENGTH = 128
REVOKE_OPTIONAL_OPERATION = "consent_revoke_optional"
REVOKE_AI_OPERATION = "consent_revoke_ai"
GRANT_OPERATION = "consent_grant"
OWNER_DENIED_MESSAGE = "Requester is not an authorized workspace data owner"


def normalize_idempotency_key(raw: str) -> str:
    key = raw.strip()
    if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Idempotency-Key must be a non-empty value of at most 128 characters",
            422,
        )
    return key


def normalize_reason(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    return cleaned or None


def normalize_policy_version(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 32:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Policy version must be non-empty", 422)
    return cleaned


def request_hash(*parts: object) -> str:
    serialized = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _to_history_item(record: ConsentRecord) -> ConsentHistoryItemData:
    spec = PURPOSE_CATALOG.get(ConsentPurpose(record.purpose))
    return ConsentHistoryItemData(
        consent_id=record.id,
        tenant_id=record.tenant_id,
        user_id=record.user_id,
        purpose=record.purpose,
        purpose_label=spec.label if spec is not None else record.purpose,
        policy_version=record.policy_version,
        decision=cast(ConsentDecisionLiteral, record.decision),
        version=record.version,
        reason=record.reason,
        event_name=record.event_name,
        correlation_id=record.correlation_id,
        decided_at=record.decided_at,
        withdrawn_at=record.withdrawn_at,
    )


class SettingsSecurityService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        repo: SettingsSecurityRepository | None = None,
        enforcement_gate: ConsentEnforcementPort | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._repo = repo or SettingsSecurityRepository()
        self._gate: ConsentEnforcementPort = enforcement_gate or SqlConsentEnforcementGate()
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    async def _resolve_verified_business(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        persist: bool,
    ) -> tuple[uuid.UUID, str]:
        if identity.role.strip() == "ADMIN":
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        classified = await self._ownership.classify_and_sync_ownership(
            session, user_id=identity.user_id, persist=persist
        )
        if classified.status != "verified" or not classified.candidate_tenant_ids:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        if classified.ownership is not None and (
            classified.ownership.ownership_status != "verified"
            or classified.ownership.owner_user_id != identity.user_id
        ):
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
            session,
            tenant_id=target_tenant_id,
            user_id=identity.user_id,
        )
        if membership is not None:
            if membership.status != "active":
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            role = membership.role
        else:
            user = await session.get(User, identity.user_id)
            if user is None or user.status != "active" or user.tenant_id != target_tenant_id:
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            if user.role.strip() == "ADMIN":
                raise ForbiddenError(OWNER_DENIED_MESSAGE)
            role = user.role
        if role != "USER" and get_settings().is_production_like:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id, role

    async def _require_authorized_owner(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        persist: bool,
    ) -> tuple[uuid.UUID, str]:
        target_tenant_id, role = await self._resolve_verified_business(
            session, identity=identity, persist=persist
        )
        if not is_authorized_consent_role(role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id, role

    async def _classify_and_commit_ownership(self, *, identity: Identity) -> uuid.UUID:
        if identity.role.strip() == "ADMIN":
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        async with self._session_factory() as session, session.begin():
            classified = await self._ownership.classify_and_sync_ownership(
                session, user_id=identity.user_id, persist=True
            )
        if classified.status != "verified" or not classified.candidate_tenant_ids:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        if classified.ownership is not None and (
            classified.ownership.ownership_status != "verified"
            or classified.ownership.owner_user_id != identity.user_id
        ):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return (
            classified.ownership.tenant_id
            if classified.ownership is not None
            else uuid.UUID(classified.candidate_tenant_ids[0])
        )

    async def get_overview(
        self,
        *,
        identity: Identity,
        history_limit: int = 50,
    ) -> ConsentOverviewData:
        bounded_limit = max(1, min(history_limit, 100))
        async with self._session_factory() as session, session.begin():
            target_tenant_id, role = await self._require_authorized_owner(
                session, identity=identity, persist=False
            )
            states = await self._repo.list_states(session, tenant_id=target_tenant_id)
            records = await self._repo.list_records(
                session, tenant_id=target_tenant_id, limit=bounded_limit
            )
        state_map = {state.purpose: state for state in states}
        items: list[ConsentItemData] = []
        for spec in PURPOSE_CATALOG.values():
            state = state_map.get(spec.purpose.value)
            if state is None:
                items.append(
                    ConsentItemData(
                        tenant_id=target_tenant_id,
                        consent_id=None,
                        purpose=spec.purpose.value,
                        label=spec.label,
                        description=spec.description,
                        consequence=spec.consequence,
                        category=spec.category.value,
                        policy_version=DEFAULT_POLICY_VERSION,
                        decision="granted",
                        version=1,
                        decided_at=None,
                        withdrawn_at=None,
                    )
                )
            else:
                items.append(
                    ConsentItemData(
                        tenant_id=state.tenant_id,
                        consent_id=state.last_record_id,
                        purpose=spec.purpose.value,
                        label=spec.label,
                        description=spec.description,
                        consequence=spec.consequence,
                        category=spec.category.value,
                        policy_version=state.policy_version,
                        decision=cast(ConsentDecisionLiteral, state.decision),
                        version=state.version,
                        decided_at=state.decided_at,
                        withdrawn_at=state.withdrawn_at,
                    )
                )
        return ConsentOverviewData(
            tenant_id=target_tenant_id,
            actor_role=role,
            can_manage_consent=is_authorized_consent_role(role),
            policy_version=DEFAULT_POLICY_VERSION,
            items=items,
            history=[_to_history_item(record) for record in records],
        )

    async def check_enforcement(
        self,
        *,
        identity: Identity,
        purpose_raw: str,
    ) -> ConsentEnforcementData:
        spec = resolve_purpose(purpose_raw)
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._require_authorized_owner(
                session, identity=identity, persist=False
            )
            gate = await self._gate.check_consent(
                session,
                tenant_id=target_tenant_id,
                purpose=spec.purpose,
            )
        return ConsentEnforcementData(
            tenant_id=gate.tenant_id,
            purpose=gate.purpose.value,
            decision=gate.decision.value,
            allowed=gate.allowed,
            policy_version=gate.policy_version,
            version=gate.version,
            withdrawn_at=gate.withdrawn_at,
        )

    async def lookup_request(
        self,
        *,
        identity: Identity,
        request_id: str,
    ) -> ConsentRequestLookupData:
        cleaned = request_id.strip()
        if not cleaned or len(cleaned) > 128:
            raise AppError(ErrorCode.VALIDATION_ERROR, "Request ID must be non-empty", 422)
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._require_authorized_owner(
                session, identity=identity, persist=False
            )
            record = await self._repo.get_record_by_correlation(
                session,
                tenant_id=target_tenant_id,
                correlation_id=cleaned,
            )
        if record is None:
            return ConsentRequestLookupData(found=False, record=None)
        return ConsentRequestLookupData(found=True, record=_to_history_item(record))

    async def revoke_optional_consent(
        self,
        *,
        identity: Identity,
        body: RevokeConsentRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> ConsentMutationData:
        spec = resolve_purpose(body.purpose)
        return await self._mutate_consent(
            identity=identity,
            spec=spec,
            target_decision=ConsentDecision.REVOKED,
            event_name=spec.revoke_event,
            operation=REVOKE_OPTIONAL_OPERATION,
            expected_version=body.expected_version,
            policy_version=body.policy_version,
            reason=body.reason,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )

    async def revoke_ai_consent(
        self,
        *,
        identity: Identity,
        body: RevokeAiConsentRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> ConsentMutationData:
        spec = resolve_purpose(body.purpose, ai_only=True)
        return await self._mutate_consent(
            identity=identity,
            spec=spec,
            target_decision=ConsentDecision.REVOKED,
            event_name=spec.revoke_event,
            operation=REVOKE_AI_OPERATION,
            expected_version=body.expected_version,
            policy_version=body.policy_version,
            reason=body.reason,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )

    async def grant_consent(
        self,
        *,
        identity: Identity,
        purpose_raw: str,
        body: GrantConsentRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> ConsentMutationData:
        spec = resolve_purpose(purpose_raw)
        return await self._mutate_consent(
            identity=identity,
            spec=spec,
            target_decision=ConsentDecision.GRANTED,
            event_name=GRANT_EVENT,
            operation=GRANT_OPERATION,
            expected_version=body.expected_version,
            policy_version=body.policy_version,
            reason=body.reason,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )

    async def _mutate_consent(
        self,
        *,
        identity: Identity,
        spec: PurposeSpec,
        target_decision: ConsentDecision,
        event_name: str,
        operation: str,
        expected_version: int,
        policy_version: str,
        reason: str | None,
        idempotency_key: str,
        correlation_id: str,
    ) -> ConsentMutationData:
        key = normalize_idempotency_key(idempotency_key)
        cleaned_policy = normalize_policy_version(policy_version)
        cleaned_reason = normalize_reason(reason)
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        digest = request_hash(
            operation,
            spec.purpose.value,
            target_decision.value,
            expected_version,
            cleaned_policy,
            cleaned_reason,
        )

        await self._classify_and_commit_ownership(identity=identity)

        record_id: uuid.UUID | None = None
        resolved_tenant_id: uuid.UUID | None = None
        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._require_authorized_owner(
                    session, identity=identity, persist=False
                )
                resolved_tenant_id = target_tenant_id
                now = datetime.now(UTC)
                state = await self._repo.get_or_create_locked_state(
                    session,
                    tenant_id=target_tenant_id,
                    purpose=spec.purpose.value,
                    now=now,
                )
                existing = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=operation,
                    idempotency_key=key,
                )
                if existing is not None:
                    if existing.request_hash != digest:
                        raise IdempotencyConflictError()
                    replayed = ConsentMutationData.model_validate(existing.response_body)
                    return replayed.model_copy(update={"replayed": True})

                if state.version != expected_version:
                    raise VersionConflictError(
                        "Consent was updated by another request "
                        f"(current version {state.version}); reload and retry"
                    )
                if state.decision == target_decision.value:
                    raise VersionConflictError(
                        f"Consent is already {target_decision.value} "
                        f"(current version {state.version}); reload and retry"
                    )

                next_version = state.version + 1
                withdrawn_at = now if target_decision is ConsentDecision.REVOKED else None
                record = await self._repo.append_record(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    purpose=spec.purpose.value,
                    policy_version=cleaned_policy,
                    decision=target_decision.value,
                    version=next_version,
                    reason=cleaned_reason,
                    event_name=event_name,
                    correlation_id=cleaned_correlation,
                    decided_at=now,
                    withdrawn_at=withdrawn_at,
                )
                state.decision = target_decision.value
                state.policy_version = cleaned_policy
                state.version = next_version
                state.last_record_id = record.id
                state.decided_by_user_id = identity.user_id
                state.decided_at = now
                state.withdrawn_at = withdrawn_at
                state.updated_at = now

                await create_audit_log(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    action=event_name,
                    resource_type="consent_record",
                    resource_id=str(record.id),
                    details={
                        "purpose": spec.purpose.value,
                        "decision": target_decision.value,
                        "policy_version": cleaned_policy,
                        "version": next_version,
                        "actor_role": role,
                        "correlation_id": cleaned_correlation,
                    },
                )

                response_data = ConsentMutationData(
                    consent_id=record.id,
                    tenant_id=record.tenant_id,
                    purpose=record.purpose,
                    decision=cast(ConsentDecisionLiteral, record.decision),
                    policy_version=record.policy_version,
                    version=record.version,
                    event_name=record.event_name,
                    correlation_id=record.correlation_id,
                    decided_at=record.decided_at,
                    withdrawn_at=record.withdrawn_at,
                    replayed=False,
                )
                await self._repo.save_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=operation,
                    idempotency_key=key,
                    request_hash=digest,
                    response_status=200,
                    response_body=response_data.model_dump(mode="json"),
                    created_at=now,
                )
                record_id = record.id
        except IntegrityError as exc:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, _ = await self._require_authorized_owner(
                    session, identity=identity, persist=False
                )
                resolved_tenant_id = target_tenant_id
                existing = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    operation=operation,
                    idempotency_key=key,
                )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError() from exc
                replayed = ConsentMutationData.model_validate(existing.response_body)
                return replayed.model_copy(update={"replayed": True})
            raise VersionConflictError(
                "Consent was updated by another request; reload and retry"
            ) from exc

        if record_id is None or resolved_tenant_id is None:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Failed to persist consent record", 500)
        async with self._session_factory() as session, session.begin():
            await self._ownership.set_tenant_context(session, resolved_tenant_id)
            persisted = await self._repo.get_record_by_id(
                session,
                tenant_id=resolved_tenant_id,
                record_id=record_id,
            )
        if persisted is None:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Failed to verify persisted consent", 500)
        return ConsentMutationData(
            consent_id=persisted.id,
            tenant_id=persisted.tenant_id,
            purpose=persisted.purpose,
            decision=cast(ConsentDecisionLiteral, persisted.decision),
            policy_version=persisted.policy_version,
            version=persisted.version,
            event_name=persisted.event_name,
            correlation_id=persisted.correlation_id,
            decided_at=persisted.decided_at,
            withdrawn_at=persisted.withdrawn_at,
            replayed=False,
        )
