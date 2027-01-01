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
    VersionConflictError,
)
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.approval.domain import (
    APPROVAL_APPROVED_EVENT,
    APPROVAL_DENIED_AUDIT_EVENT,
    APPROVAL_REJECTED_EVENT,
    APPROVAL_REPLAYED_AUDIT_EVENT,
    APPROVAL_REVISION_EVENT,
    can_transition_from_pending,
    compute_payload_hash,
    compute_request_hash,
    is_approval_expired,
    is_authorized_approval_role,
    is_high_risk,
    is_reauth_fresh,
    is_unique_violation,
    normalize_idempotency_key,
    normalize_reason,
    normalize_status_filter,
    reject_nul_bytes,
)
from oxii.modules.approval.models import ApprovalDecision, ApprovalRequest
from oxii.modules.approval.repository import ApprovalRepository
from oxii.modules.approval.schemas import (
    ApprovalDecisionData,
    ApprovalDecisionLiteral,
    ApprovalListData,
    ApprovalLookupData,
    ApprovalMutationData,
    ApprovalRequestData,
    ApprovalStatusLiteral,
    CurrencyLiteral,
    DecideApprovalRequest,
    RequestRevisionInput,
    RiskLevelLiteral,
)
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository

DECIDE_OPERATION = "approval_decide"
REVISION_OPERATION = "approval_revision"
OWNER_DENIED_MESSAGE = "Requester is not authorized to confirm actions for this business"
ITEM_DENIED_MESSAGE = "Approval request is unavailable or belongs to another business"


def _to_request_data(row: ApprovalRequest) -> ApprovalRequestData:
    return ApprovalRequestData(
        id=row.id,
        tenant_id=row.tenant_id,
        action_type=row.action_type,
        title=row.title,
        summary=row.summary,
        risk_level=cast(RiskLevelLiteral, row.risk_level),
        estimated_cost_amount=row.estimated_cost_amount,
        currency=cast(CurrencyLiteral, row.currency),
        evidence=row.evidence if isinstance(row.evidence, dict) else {},
        payload=row.payload if isinstance(row.payload, dict) else {},
        payload_version=row.payload_version,
        payload_hash=row.payload_hash,
        policy_version=row.policy_version,
        status=cast(ApprovalStatusLiteral, row.status),
        version=row.version,
        proposed_by=row.proposed_by,
        expires_at=row.expires_at,
        reauth_required=row.reauth_required,
        last_decision_id=row.last_decision_id,
        last_reason=row.last_reason,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _to_decision_data(
    row: ApprovalDecision,
    *,
    proposal_title: str | None = None,
    proposal_summary: str | None = None,
) -> ApprovalDecisionData:
    return ApprovalDecisionData(
        id=row.id,
        tenant_id=row.tenant_id,
        approval_request_id=row.approval_request_id,
        decided_by_user_id=row.decided_by_user_id,
        decision=cast(ApprovalDecisionLiteral, row.decision),
        payload_version=row.payload_version,
        payload_hash=row.payload_hash,
        policy_version=row.policy_version,
        request_version=row.request_version,
        reason=row.reason,
        reauthenticated_at=row.reauthenticated_at,
        event_name=row.event_name,
        correlation_id=row.correlation_id,
        outcome_status=row.outcome_status,
        decided_at=row.decided_at,
        proposal_title=proposal_title,
        proposal_summary=proposal_summary,
    )


class ApprovalService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        repo: ApprovalRepository | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._repo = repo or ApprovalRepository()
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    async def _resolve_verified_business(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        persist: bool,
    ) -> tuple[uuid.UUID, str]:
        if not is_authorized_approval_role(identity.role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        user = await session.get(User, identity.user_id)
        if user is None or user.status != "active" or user.role.strip() == "ADMIN":
            raise ForbiddenError("Account is inactive or suspended")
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
        if not is_authorized_approval_role(role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id, role

    async def _record_denial_and_raise(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        resource_id: str | None,
        reason: str,
        correlation_id: str,
        exc: AppError,
        extra_details: dict[str, object] | None = None,
    ) -> None:
        details: dict[str, object] = {
            "reason": reason,
            "correlation_id": correlation_id,
        }
        if extra_details:
            details.update(extra_details)
        async with self._session_factory() as session, session.begin():
            await self._ownership.set_tenant_context(session, tenant_id)
            await create_audit_log(
                session,
                tenant_id=tenant_id,
                user_id=user_id,
                action=APPROVAL_DENIED_AUDIT_EVENT,
                resource_type="approval_request",
                resource_id=resource_id,
                details=details,
            )
        raise exc

    async def _classify_and_record_denial(
        self,
        *,
        identity: Identity,
        correlation_id: str,
    ) -> uuid.UUID:
        if not is_authorized_approval_role(identity.role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        suspended_tenant_id: uuid.UUID | None = None
        denied_reason: str | None = None
        target_tenant_id: uuid.UUID | None = None
        async with self._session_factory() as session, session.begin():
            user = await session.get(User, identity.user_id)
            if user is None or user.status != "active":
                if user is not None:
                    suspended_tenant_id = user.tenant_id
                denied_reason = "account_suspended_or_inactive"
            else:
                classified = await self._ownership.classify_and_sync_ownership(
                    session, user_id=identity.user_id, persist=True
                )
                if classified.status != "verified" or not classified.candidate_tenant_ids:
                    denied_reason = "ownership_not_verified"
                else:
                    target_tenant_id = (
                        classified.ownership.tenant_id
                        if classified.ownership is not None
                        else uuid.UUID(classified.candidate_tenant_ids[0])
                    )
        if denied_reason == "account_suspended_or_inactive":
            if suspended_tenant_id is not None:
                await self._record_denial_and_raise(
                    tenant_id=suspended_tenant_id,
                    user_id=identity.user_id,
                    resource_id=None,
                    reason=denied_reason,
                    correlation_id=correlation_id,
                    exc=ForbiddenError("Account is inactive or suspended"),
                )
            raise ForbiddenError("Account is inactive or suspended")
        if denied_reason is not None or target_tenant_id is None:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        if target_tenant_id != identity.tenant_id:
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id

    async def list_approvals(
        self,
        *,
        identity: Identity,
        status_raw: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> ApprovalListData:
        bounded_limit = max(1, min(limit, 100))
        bounded_offset = max(0, offset)
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            status_filter = normalize_status_filter(status_raw)
            rows, total, pending_count = await self._repo.list_requests(
                session,
                tenant_id=target_tenant_id,
                status_filter=status_filter,
                now=datetime.now(UTC),
                limit=bounded_limit,
                offset=bounded_offset,
            )
            decisions = await self._repo.list_recent_decisions(
                session, tenant_id=target_tenant_id, limit=20
            )
        return ApprovalListData(
            tenant_id=target_tenant_id,
            items=[_to_request_data(row) for row in rows],
            recent_decisions=[
                _to_decision_data(
                    dec,
                    proposal_title=title,
                    proposal_summary=summary,
                )
                for dec, title, summary in decisions
            ],
            total=total,
            pending_count=pending_count,
            limit=bounded_limit,
            offset=bounded_offset,
        )

    async def lookup_request(
        self,
        *,
        identity: Identity,
        request_id: str,
    ) -> ApprovalLookupData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            cleaned = reject_nul_bytes(request_id, "request_id").strip()
            if not cleaned or len(cleaned) > 128:
                raise AppError(ErrorCode.VALIDATION_ERROR, "Request ID must be non-empty", 422)
            decision = await self._repo.get_decision_by_correlation(
                session, tenant_id=target_tenant_id, correlation_id=cleaned
            )
        if decision is None:
            return ApprovalLookupData(found=False, decision=None)
        return ApprovalLookupData(found=True, decision=_to_decision_data(decision))

    async def submit_decision(
        self,
        *,
        identity: Identity,
        body: DecideApprovalRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> ApprovalMutationData:
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        await self._classify_and_record_denial(
            identity=identity, correlation_id=cleaned_correlation
        )

        key = normalize_idempotency_key(idempotency_key)
        reason = normalize_reason(body.reason)
        digest = compute_request_hash(
            DECIDE_OPERATION,
            str(body.approval_id),
            body.decision,
            body.expected_version,
            body.payload_version,
            body.payload_hash,
            body.policy_version,
            reason,
        )

        canceled_denial: tuple[uuid.UUID, str, dict[str, object]] | None = None
        decision_id: uuid.UUID | None = None
        req_id: uuid.UUID | None = None
        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                now = datetime.now(UTC)
                existing_idem = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=DECIDE_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    await create_audit_log(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        action=APPROVAL_REPLAYED_AUDIT_EVENT,
                        resource_type="approval_request",
                        resource_id=str(body.approval_id),
                        details={
                            "operation": DECIDE_OPERATION,
                            "correlation_id": cleaned_correlation,
                        },
                    )
                    replayed = ApprovalMutationData.model_validate(existing_idem.response_body)
                    return replayed.model_copy(update={"replayed": True})

                req = await self._repo.get_request_by_id(
                    session,
                    tenant_id=target_tenant_id,
                    approval_id=body.approval_id,
                    for_update=True,
                )
                if req is None:
                    raise ForbiddenError(ITEM_DENIED_MESSAGE)
                if req.proposed_by == str(identity.user_id):
                    raise ForbiddenError("The proposer cannot confirm their own action")
                if req.status == "canceled":
                    canceled_denial = (
                        target_tenant_id,
                        str(req.id),
                        {
                            "operation": DECIDE_OPERATION,
                            "payload_version": req.payload_version,
                            "request_version": req.version,
                        },
                    )
                elif not can_transition_from_pending(req.status):
                    raise VersionConflictError(
                        f"Approval request is already {req.status}; reload and review"
                    )
                elif is_approval_expired(req.created_at, req.expires_at, now=now):
                    raise VersionConflictError(
                        "Approval request has expired; request a fresh confirmation"
                    )
                elif req.version != body.expected_version:
                    raise VersionConflictError(
                        "Approval request was updated by another request "
                        f"(current version {req.version}); reload and retry"
                    )
                else:
                    actual_hash = compute_payload_hash(req.payload)
                    if (
                        req.payload_version != body.payload_version
                        or req.payload_hash != body.payload_hash
                        or actual_hash != body.payload_hash
                        or req.policy_version != body.policy_version
                    ):
                        raise VersionConflictError(
                            "Payload or policy changed after review; fresh confirmation required"
                        )
                    verified_reauth_at: datetime | None = None
                    if body.decision == "approved" and is_high_risk(
                        req.risk_level,
                        req.reauth_required,
                        req.estimated_cost_amount,
                        req.currency,
                    ):
                        auth_session = (
                            await session.get(AuthSession, identity.session_id)
                            if identity.session_id is not None
                            else None
                        )
                        session_auth_time = (
                            auth_session.created_at
                            if auth_session is not None and auth_session.revoked_at is None
                            else None
                        )
                        if not is_reauth_fresh(session_auth_time, now=now):
                            raise ForbiddenError(
                                "Recent re-authentication is required for high-risk approval"
                            )
                        verified_reauth_at = session_auth_time

                    event_name = (
                        APPROVAL_APPROVED_EVENT
                        if body.decision == "approved"
                        else APPROVAL_REJECTED_EVENT
                    )
                    next_version = req.version + 1
                    outcome_status = (
                        "approved_pending_execution" if body.decision == "approved" else "recorded"
                    )
                    decision = await self._repo.append_decision(
                        session,
                        tenant_id=target_tenant_id,
                        approval_request_id=req.id,
                        decided_by_user_id=identity.user_id,
                        decision=body.decision,
                        payload_version=req.payload_version,
                        payload_hash=actual_hash,
                        policy_version=req.policy_version,
                        request_version=next_version,
                        reason=reason,
                        reauthenticated_at=verified_reauth_at,
                        event_name=event_name,
                        correlation_id=cleaned_correlation,
                        outcome_status=outcome_status,
                        decided_at=now,
                    )
                    req.status = body.decision
                    req.version = next_version
                    req.last_decision_id = decision.id
                    req.last_reason = reason
                    req.updated_at = now
                    await session.flush()

                    await create_audit_log(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        action=event_name,
                        resource_type="approval_decision",
                        resource_id=str(decision.id),
                        details={
                            "approval_request_id": str(req.id),
                            "decision": body.decision,
                            "payload_version": req.payload_version,
                            "policy_version": req.policy_version,
                            "actor_role": role,
                            "correlation_id": cleaned_correlation,
                        },
                    )

                    response_data = ApprovalMutationData(
                        request=_to_request_data(req),
                        decision=_to_decision_data(decision),
                        status=cast(ApprovalStatusLiteral, req.status),
                        event_name=event_name,
                        correlation_id=cleaned_correlation,
                        replayed=False,
                    )
                    await self._repo.save_idempotency(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        operation=DECIDE_OPERATION,
                        idempotency_key=key,
                        request_hash=digest,
                        response_status=200,
                        response_body=response_data.model_dump(mode="json"),
                        created_at=now,
                    )
                    decision_id = decision.id
                    req_id = req.id
        except IntegrityError as exc:
            if not is_unique_violation(exc):
                raise
            return await self._recover_idempotency_or_conflict(
                identity=identity,
                operation=DECIDE_OPERATION,
                idempotency_key=key,
                digest=digest,
                exc=exc,
            )

        if canceled_denial is not None:
            await self._record_denial_and_raise(
                tenant_id=canceled_denial[0],
                user_id=identity.user_id,
                resource_id=canceled_denial[1],
                reason="proposal_canceled",
                correlation_id=cleaned_correlation,
                exc=VersionConflictError(
                    "Proposal was canceled and cannot be confirmed or executed"
                ),
                extra_details=canceled_denial[2],
            )
        if decision_id is None or req_id is None:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Failed to persist approval outcome", 500)
        return await self._read_verified_outcome(
            identity=identity, request_id=req_id, decision_id=decision_id
        )

    async def request_revision(
        self,
        *,
        identity: Identity,
        approval_id: uuid.UUID,
        body: RequestRevisionInput,
        idempotency_key: str,
        correlation_id: str,
    ) -> ApprovalMutationData:
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        await self._classify_and_record_denial(
            identity=identity, correlation_id=cleaned_correlation
        )

        key = normalize_idempotency_key(idempotency_key)
        reason = normalize_reason(body.reason)
        if not reason or len(reason) < 3:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                "Revision reason must be at least 3 characters",
                422,
            )
        digest = compute_request_hash(
            REVISION_OPERATION,
            str(approval_id),
            body.expected_version,
            body.payload_version,
            body.payload_hash,
            reason,
        )

        canceled_denial: tuple[uuid.UUID, str, dict[str, object]] | None = None
        decision_id: uuid.UUID | None = None
        req_id: uuid.UUID | None = None
        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                now = datetime.now(UTC)
                existing_idem = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=REVISION_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    await create_audit_log(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        action=APPROVAL_REPLAYED_AUDIT_EVENT,
                        resource_type="approval_request",
                        resource_id=str(approval_id),
                        details={
                            "operation": REVISION_OPERATION,
                            "correlation_id": cleaned_correlation,
                        },
                    )
                    replayed = ApprovalMutationData.model_validate(existing_idem.response_body)
                    return replayed.model_copy(update={"replayed": True})

                req = await self._repo.get_request_by_id(
                    session,
                    tenant_id=target_tenant_id,
                    approval_id=approval_id,
                    for_update=True,
                )
                if req is None:
                    raise ForbiddenError(ITEM_DENIED_MESSAGE)
                if req.status == "canceled":
                    canceled_denial = (
                        target_tenant_id,
                        str(req.id),
                        {
                            "operation": REVISION_OPERATION,
                            "payload_version": req.payload_version,
                            "request_version": req.version,
                        },
                    )
                elif not can_transition_from_pending(req.status):
                    raise VersionConflictError(
                        f"Approval request is already {req.status}; reload and review"
                    )
                elif is_approval_expired(req.created_at, req.expires_at, now=now):
                    raise VersionConflictError("Approval request has expired")
                elif req.version != body.expected_version:
                    raise VersionConflictError(
                        "Approval request was updated by another request "
                        f"(current version {req.version}); reload and retry"
                    )
                else:
                    actual_hash = compute_payload_hash(req.payload)
                    if (
                        req.payload_version != body.payload_version
                        or req.payload_hash != body.payload_hash
                        or actual_hash != body.payload_hash
                    ):
                        raise VersionConflictError(
                            "Payload changed after review; reload before requesting revision"
                        )

                    next_version = req.version + 1
                    decision = await self._repo.append_decision(
                        session,
                        tenant_id=target_tenant_id,
                        approval_request_id=req.id,
                        decided_by_user_id=identity.user_id,
                        decision="revision_requested",
                        payload_version=req.payload_version,
                        payload_hash=actual_hash,
                        policy_version=req.policy_version,
                        request_version=next_version,
                        reason=reason,
                        reauthenticated_at=None,
                        event_name=APPROVAL_REVISION_EVENT,
                        correlation_id=cleaned_correlation,
                        outcome_status="revision_pending",
                        decided_at=now,
                    )
                    req.status = "revision_requested"
                    req.version = next_version
                    req.last_decision_id = decision.id
                    req.last_reason = reason
                    req.updated_at = now
                    await session.flush()

                    await create_audit_log(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        action=APPROVAL_REVISION_EVENT,
                        resource_type="approval_decision",
                        resource_id=str(decision.id),
                        details={
                            "approval_request_id": str(req.id),
                            "decision": "revision_requested",
                            "payload_version": req.payload_version,
                            "policy_version": req.policy_version,
                            "actor_role": role,
                            "correlation_id": cleaned_correlation,
                        },
                    )

                    response_data = ApprovalMutationData(
                        request=_to_request_data(req),
                        decision=_to_decision_data(
                            decision,
                            proposal_title=req.title,
                            proposal_summary=req.summary,
                        ),
                        status="revision_requested",
                        event_name=APPROVAL_REVISION_EVENT,
                        correlation_id=cleaned_correlation,
                        replayed=False,
                    )
                    await self._repo.save_idempotency(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        operation=REVISION_OPERATION,
                        idempotency_key=key,
                        request_hash=digest,
                        response_status=200,
                        response_body=response_data.model_dump(mode="json"),
                        created_at=now,
                    )
                    decision_id = decision.id
                    req_id = req.id
        except IntegrityError as exc:
            if not is_unique_violation(exc):
                raise
            return await self._recover_idempotency_or_conflict(
                identity=identity,
                operation=REVISION_OPERATION,
                idempotency_key=key,
                digest=digest,
                exc=exc,
            )

        if canceled_denial is not None:
            await self._record_denial_and_raise(
                tenant_id=canceled_denial[0],
                user_id=identity.user_id,
                resource_id=canceled_denial[1],
                reason="proposal_canceled",
                correlation_id=cleaned_correlation,
                exc=VersionConflictError("Canceled proposal cannot be revised"),
                extra_details=canceled_denial[2],
            )
        if decision_id is None or req_id is None:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Failed to persist approval outcome", 500)
        return await self._read_verified_outcome(
            identity=identity, request_id=req_id, decision_id=decision_id
        )

    async def _read_verified_outcome(
        self,
        *,
        identity: Identity,
        request_id: uuid.UUID,
        decision_id: uuid.UUID,
    ) -> ApprovalMutationData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            verified_req = await self._repo.get_request_by_id(
                session, tenant_id=target_tenant_id, approval_id=request_id
            )
            verified_dec = await self._repo.get_decision_by_id(
                session, tenant_id=target_tenant_id, decision_id=decision_id
            )
        if verified_req is None or verified_dec is None:
            raise AppError(ErrorCode.INTERNAL_ERROR, "Failed to verify approval outcome", 500)
        return ApprovalMutationData(
            request=_to_request_data(verified_req),
            decision=_to_decision_data(
                verified_dec,
                proposal_title=verified_req.title,
                proposal_summary=verified_req.summary,
            ),
            status=cast(ApprovalStatusLiteral, verified_req.status),
            event_name=verified_dec.event_name,
            correlation_id=verified_dec.correlation_id,
            replayed=False,
        )

    async def _recover_idempotency_or_conflict(
        self,
        *,
        identity: Identity,
        operation: str,
        idempotency_key: str,
        digest: str,
        exc: IntegrityError,
    ) -> ApprovalMutationData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            existing = await self._repo.get_idempotency(
                session,
                tenant_id=target_tenant_id,
                user_id=identity.user_id,
                operation=operation,
                idempotency_key=idempotency_key,
            )
        if existing is not None:
            if existing.request_hash != digest:
                raise IdempotencyConflictError() from exc
            replayed = ApprovalMutationData.model_validate(existing.response_body)
            return replayed.model_copy(update={"replayed": True})
        raise VersionConflictError(
            "Approval request was updated by another request; reload and retry"
        ) from exc
