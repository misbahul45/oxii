from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    IdempotencyConflictError,
    NotFoundError,
)
from oxii.core.security import Identity
from oxii.modules.administration import repository as repo
from oxii.modules.administration.domain import (
    ACCOUNT_RESTORE_OPERATION,
    ACCOUNT_SUSPEND_OPERATION,
    ACCOUNT_VERIFIED_EVENT,
    ACTION_ACCOUNT_RESTORED,
    ACTION_ACCOUNT_SUSPENDED,
    ACTION_SUBSCRIPTION_ADJUSTED,
    ACTION_SUPPORT_ACCESS_GRANTED,
    ACTION_SUPPORT_ACCESS_REVOKED,
    ADJUSTMENT_OPERATION,
    ADJUSTMENT_VERIFIED_EVENT,
    GRANT_STATUS_GRANTED,
    GRANT_STATUS_REQUESTED,
    GRANT_STATUS_REVOKED,
    REVIEW_OPERATION,
    REVIEWED_EVENT,
    REVOKE_OPERATION,
    SUBSCRIPTION_STATUSES,
    SUPPORT_ACCESS_REVOKED_EVENT,
)
from oxii.modules.administration.models import AdministrativeAction, SupportGrant
from oxii.modules.administration.schemas import (
    AccessReviewData,
    AccountListData,
    AccountListItem,
    AccountMutationBody,
    AccountMutationData,
    AdjustmentBody,
    AdjustmentData,
    AdjustmentListData,
    AdjustmentListItem,
    AdminActionListData,
    AdminActionListItem,
    GrantListData,
    GrantListItem,
    NewAccessRequestBody,
    NewAccessRequestData,
    ReviewAccessRequestBody,
    RevokeGrantBody,
    RevokeGrantData,
)
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.auth import repository as auth_repo
from oxii.modules.billing.models import SubscriptionRecord
from oxii.modules.support import repository as support_repo
from oxii.modules.support.domain import (
    MAX_REASON_LENGTH,
    normalize_idempotency_key,
    request_hash,
)


def _validation_error(message: str) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, message, 422)


def _conflict(message: str) -> AppError:
    return AppError(ErrorCode.VERSION_CONFLICT, message, 409)


class AdministrationService:
    def __init__(self, *, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    def _require_admin(self, identity: Identity) -> None:
        if identity.role != "ADMIN":
            raise ForbiddenError("Platform ADMIN access required")

    async def review_access_request(
        self,
        *,
        identity: Identity,
        body: ReviewAccessRequestBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> AccessReviewData:
        self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            grant_uuid = uuid.UUID(body.grant_id)
        except ValueError as exc:
            raise _validation_error("grant_id tidak valid") from exc
        now = datetime.now(UTC)
        if body.expires_at <= now:
            raise _validation_error("expires_at harus berada di masa depan")
        digest = request_hash(
            REVIEW_OPERATION, str(grant_uuid), body.reason, body.expires_at.isoformat()
        )
        async with self._session_factory() as session, session.begin():
            grant = await repo.get_grant_locked(session, grant_id=grant_uuid)
            if grant is None:
                raise NotFoundError()
            existing = await support_repo.get_idempotency_record(
                session,
                tenant_id=grant.tenant_id,
                operation=REVIEW_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return AccessReviewData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            if grant.status != GRANT_STATUS_REQUESTED:
                raise _conflict("Permintaan akses sudah ditinjau")
            if not repo.owner_approval_granted(grant):
                raise _conflict(
                    "Persetujuan pemilik tidak ada; permintaan tetap berstatus requested"
                )
            grant.status = GRANT_STATUS_GRANTED
            grant.support_actor_id = identity.user_id
            grant.decided_by_user_id = identity.user_id
            grant.expires_at = body.expires_at
            grant.updated_at = now
            request_uuid = uuid.uuid4()
            await repo.create_administrative_action(
                session,
                AdministrativeAction(
                    actor_user_id=identity.user_id,
                    action=ACTION_SUPPORT_ACCESS_GRANTED,
                    target_type="support_grant",
                    target_id=grant.id,
                    reason=body.reason[:MAX_REASON_LENGTH],
                    request_id=request_uuid,
                    details={
                        "scope": grant.scope,
                        "expires_at": body.expires_at.isoformat(),
                        "correlation_id": correlation_id,
                        "event": REVIEWED_EVENT,
                    },
                ),
            )
            data = AccessReviewData(
                request_id=str(grant.request_id),
                grant_id=str(grant.id),
                status="reviewed",
                grant_status=GRANT_STATUS_GRANTED,
                reason=body.reason,
                expires_at=body.expires_at,
                event=REVIEWED_EVENT,
                replayed=False,
            )
            await support_repo.save_idempotency_record(
                session,
                tenant_id=grant.tenant_id,
                operation=REVIEW_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=grant.tenant_id,
                user_id=identity.user_id,
                action="administration.reviewed",
                resource_type="support_grant",
                resource_id=str(grant.id),
                details={
                    "reason": body.reason,
                    "expires_at": body.expires_at.isoformat(),
                    "correlation_id": correlation_id,
                    "event": REVIEWED_EVENT,
                },
            )
        return data

    async def create_access_request(
        self,
        *,
        identity: Identity,
        body: NewAccessRequestBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> NewAccessRequestData:
        self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            tenant_uuid = uuid.UUID(body.tenant_id)
            subject_uuid = uuid.UUID(body.subject_user_id)
            ticket_uuid = uuid.UUID(body.ticket_id)
        except ValueError as exc:
            raise _validation_error("tenant_id, subject_user_id dan ticket_id harus UUID") from exc
        digest = request_hash(
            "administration.access_request_new",
            str(tenant_uuid),
            str(subject_uuid),
            str(ticket_uuid),
            body.reason,
        )
        async with self._session_factory() as session, session.begin():
            existing = await support_repo.get_idempotency_record(
                session,
                tenant_id=tenant_uuid,
                operation="administration.access_request_new",
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return NewAccessRequestData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            tenant = await repo.get_tenant(session, tenant_id=tenant_uuid)
            subject = await repo.get_user(session, user_id=subject_uuid)
            ticket = await support_repo.get_request_by_id(session, request_id=ticket_uuid)
            if tenant is None or subject is None or subject.tenant_id != tenant_uuid:
                raise NotFoundError()
            if ticket is None or ticket.tenant_id != tenant_uuid:
                raise NotFoundError()
            if ticket.requester_user_id != subject_uuid:
                raise _validation_error("subject_user_id harus pemilik tiket")
            grant = await repo.create_grant(
                session,
                SupportGrant(
                    tenant_id=tenant_uuid,
                    support_actor_id=None,
                    subject_user_id=subject_uuid,
                    request_id=uuid.uuid4(),
                    scope={"resource": "support_tickets", "ticket_ids": [str(ticket_uuid)]},
                    reason=body.reason[:MAX_REASON_LENGTH],
                    status=GRANT_STATUS_REQUESTED,
                    owner_approval=None,
                ),
            )
            data = NewAccessRequestData(
                grant_id=str(grant.id),
                request_id=str(grant.request_id),
                status=grant.status,
                owner_approved=False,
                replayed=False,
            )
            await support_repo.save_idempotency_record(
                session,
                tenant_id=tenant_uuid,
                operation="administration.access_request_new",
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=tenant_uuid,
                user_id=identity.user_id,
                action="administration.access_requested",
                resource_type="support_grant",
                resource_id=str(grant.id),
                details={
                    "ticket_id": str(ticket_uuid),
                    "owner_approved": False,
                    "correlation_id": correlation_id,
                },
            )
        return data

    async def list_access_requests(
        self,
        *,
        identity: Identity,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> GrantListData:
        self._require_admin(identity)
        async with self._session_factory() as session:
            grants = await repo.list_grants(session, status=status, limit=limit, offset=offset)
            total = await repo.count_grants(session, status=status)
        return GrantListData(items=[self._grant_item(grant) for grant in grants], total=total)

    async def list_active_grants(
        self, *, identity: Identity, limit: int = 100, offset: int = 0
    ) -> GrantListData:
        self._require_admin(identity)
        async with self._session_factory() as session:
            now = datetime.now(UTC)
            grants = await repo.list_active_grants_for_actor(
                session, actor_id=identity.user_id, now=now
            )
            total = len(grants)
        return GrantListData(items=[self._grant_item(grant) for grant in grants], total=total)

    def _grant_item(self, grant: SupportGrant) -> GrantListItem:
        return GrantListItem(
            grant_id=str(grant.id),
            request_id=str(grant.request_id),
            tenant_id=str(grant.tenant_id),
            support_actor_id=str(grant.support_actor_id) if grant.support_actor_id else None,
            subject_user_id=str(grant.subject_user_id),
            scope=grant.scope if isinstance(grant.scope, dict) else {},
            reason=grant.reason,
            status=grant.status,
            owner_approved=repo.owner_approval_granted(grant),
            expires_at=grant.expires_at,
            revoked_at=grant.revoked_at,
            created_at=grant.created_at,
        )

    async def revoke_grant(
        self,
        *,
        identity: Identity,
        grant_id: str,
        body: RevokeGrantBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> RevokeGrantData:
        self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            grant_uuid = uuid.UUID(grant_id)
            request_uuid = uuid.UUID(body.request_id)
        except ValueError as exc:
            raise _validation_error("grant_id dan request_id harus UUID") from exc
        digest = request_hash(REVOKE_OPERATION, str(grant_uuid), str(request_uuid))
        async with self._session_factory() as session, session.begin():
            grant = await repo.get_grant_locked(session, grant_id=grant_uuid)
            if grant is None:
                raise NotFoundError()
            existing = await support_repo.get_idempotency_record(
                session,
                tenant_id=grant.tenant_id,
                operation=REVOKE_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return RevokeGrantData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            if grant.request_id != request_uuid:
                raise _conflict("Grant tidak cocok dengan permintaan pencabutan")
            if grant.status != GRANT_STATUS_GRANTED:
                raise _conflict("Grant tidak aktif atau sudah dicabut")
            now = datetime.now(UTC)
            if grant.support_actor_id is not None:
                live = await repo.count_live_sessions(
                    session, user_id=grant.support_actor_id, now=now
                )
                if live > 0:
                    raise _conflict("Sesi operator masih aktif; pencabutan ditolak")
            grant.status = GRANT_STATUS_REVOKED
            grant.revoked_at = now
            grant.updated_at = now
            await repo.create_administrative_action(
                session,
                AdministrativeAction(
                    actor_user_id=identity.user_id,
                    action=ACTION_SUPPORT_ACCESS_REVOKED,
                    target_type="support_grant",
                    target_id=grant.id,
                    reason="Pencabutan akses dukungan sementara",
                    request_id=request_uuid,
                    details={
                        "correlation_id": correlation_id,
                        "event": SUPPORT_ACCESS_REVOKED_EVENT,
                    },
                ),
            )
            data = RevokeGrantData(
                grant_id=str(grant.id),
                status="revoked",
                revoked_at=now,
                event=SUPPORT_ACCESS_REVOKED_EVENT,
                replayed=False,
            )
            await support_repo.save_idempotency_record(
                session,
                tenant_id=grant.tenant_id,
                operation=REVOKE_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=grant.tenant_id,
                user_id=identity.user_id,
                action="administration.support_access_revoked",
                resource_type="support_grant",
                resource_id=str(grant.id),
                details={
                    "request_id": str(request_uuid),
                    "correlation_id": correlation_id,
                    "event": SUPPORT_ACCESS_REVOKED_EVENT,
                },
            )
        return data

    async def list_accounts(
        self, *, identity: Identity, limit: int = 100, offset: int = 0
    ) -> AccountListData:
        self._require_admin(identity)
        async with self._session_factory() as session:
            accounts = await repo.list_accounts(session, limit=limit, offset=offset)
            total = await repo.count_accounts(session)
        items = [
            AccountListItem(
                user_id=str(user.id),
                email=user.email,
                role=user.role,
                status=user.status,
                tenant_slug=slug,
                email_verified_at=user.email_verified_at,
                created_at=user.created_at,
            )
            for user, slug in accounts
        ]
        return AccountListData(items=items, total=total)

    async def suspend_account(
        self,
        *,
        identity: Identity,
        user_id: str,
        body: AccountMutationBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> AccountMutationData:
        return await self._set_account_status(
            identity=identity,
            user_id=user_id,
            body=body,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            target_status="suspended",
            operation=ACCOUNT_SUSPEND_OPERATION,
            action=ACTION_ACCOUNT_SUSPENDED,
            audit_action="account.suspended",
        )

    async def restore_account(
        self,
        *,
        identity: Identity,
        user_id: str,
        body: AccountMutationBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> AccountMutationData:
        return await self._set_account_status(
            identity=identity,
            user_id=user_id,
            body=body,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            target_status="active",
            operation=ACCOUNT_RESTORE_OPERATION,
            action=ACTION_ACCOUNT_RESTORED,
            audit_action="account.restored",
        )

    async def _set_account_status(
        self,
        *,
        identity: Identity,
        user_id: str,
        body: AccountMutationBody,
        idempotency_key: str,
        correlation_id: str,
        target_status: str,
        operation: str,
        action: str,
        audit_action: str,
    ) -> AccountMutationData:
        self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            target_uuid = uuid.UUID(user_id)
        except ValueError as exc:
            raise _validation_error("user_id tidak valid") from exc
        current_status = "suspended" if target_status == "active" else "active"
        digest = request_hash(operation, str(target_uuid), body.reason, target_status)
        async with self._session_factory() as session, session.begin():
            existing = await support_repo.get_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=operation,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return AccountMutationData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            target = await repo.get_user_locked(session, user_id=target_uuid)
            if target is None:
                raise NotFoundError()
            if target.role == "ADMIN":
                raise ForbiddenError("Akun platform ADMIN tidak dapat diubah")
            if target.status == target_status:
                raise _conflict(f"Akun sudah berstatus {target_status}")
            if target.status != current_status:
                raise _conflict(f"Akun berstatus {target.status}; tidak dapat diubah")
            now = datetime.now(UTC)
            target.status = target_status
            sessions_revoked = 0
            if target_status == "suspended":
                sessions_revoked = await auth_repo.revoke_user_sessions(
                    session, user_id=target.id, reason=audit_action, revoked_at=now
                )
            request_uuid = uuid.uuid4()
            await repo.create_administrative_action(
                session,
                AdministrativeAction(
                    actor_user_id=identity.user_id,
                    action=action,
                    target_type="account",
                    target_id=target.id,
                    reason=body.reason[:MAX_REASON_LENGTH],
                    request_id=request_uuid,
                    details={
                        "before": current_status,
                        "after": target_status,
                        "sessions_revoked": sessions_revoked,
                        "correlation_id": correlation_id,
                        "event": ACCOUNT_VERIFIED_EVENT,
                    },
                ),
            )
            data = AccountMutationData(
                user_id=str(target.id),
                status=target_status,
                sessions_revoked=sessions_revoked,
                event=ACCOUNT_VERIFIED_EVENT,
                replayed=False,
            )
            await support_repo.save_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=operation,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=target.tenant_id,
                user_id=identity.user_id,
                action=audit_action,
                resource_type="account",
                resource_id=str(target.id),
                details={
                    "reason": body.reason,
                    "before": current_status,
                    "after": target_status,
                    "sessions_revoked": sessions_revoked,
                    "correlation_id": correlation_id,
                    "event": ACCOUNT_VERIFIED_EVENT,
                },
            )
        return data

    async def create_adjustment(
        self,
        *,
        identity: Identity,
        body: AdjustmentBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> AdjustmentData:
        self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            target_uuid = uuid.UUID(body.target_id)
        except ValueError as exc:
            raise _validation_error("target_id harus UUID") from exc
        if body.target_type.value != "subscription":
            raise _validation_error("target_type tidak didukung")
        if body.field == "status" and body.new_value not in SUBSCRIPTION_STATUSES:
            raise _validation_error("status langganan tidak valid")
        parsed_period_end: datetime | None = None
        if body.field == "period_end":
            try:
                parsed_period_end = datetime.fromisoformat(body.new_value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise _validation_error("period_end harus berformat ISO 8601") from exc
            if parsed_period_end.tzinfo is None or parsed_period_end.utcoffset() is None:
                raise _validation_error("period_end harus memuat zona waktu")
        digest = request_hash(
            ADJUSTMENT_OPERATION,
            body.target_type.value,
            str(target_uuid),
            body.field,
            body.expected_before,
            body.new_value,
            body.reason,
        )
        async with self._session_factory() as session, session.begin():
            subscription = (
                await session.execute(
                    select(SubscriptionRecord)
                    .where(SubscriptionRecord.id == target_uuid)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if subscription is None:
                raise NotFoundError()
            existing = await support_repo.get_idempotency_record(
                session,
                tenant_id=subscription.business_id,
                operation=ADJUSTMENT_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return AdjustmentData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            current = (
                subscription.status
                if body.field == "status"
                else subscription.period_end.isoformat()
            )
            if current != body.expected_before:
                raise _conflict(f"Nilai {body.field} saat ini tidak cocok dengan expected_before")
            now = datetime.now(UTC)
            if body.field == "status":
                subscription.status = body.new_value
                after = body.new_value
            else:
                if parsed_period_end is None:
                    raise _validation_error("period_end harus berformat ISO 8601")
                if parsed_period_end <= subscription.period_start:
                    raise _conflict("period_end harus lebih besar dari period_start")
                subscription.period_end = parsed_period_end
                after = body.new_value
            subscription.version += 1
            subscription.updated_at = now
            request_uuid = uuid.uuid4()
            action_record = await repo.create_administrative_action(
                session,
                AdministrativeAction(
                    actor_user_id=identity.user_id,
                    action=ACTION_SUBSCRIPTION_ADJUSTED,
                    target_type="subscription",
                    target_id=subscription.id,
                    reason=body.reason[:MAX_REASON_LENGTH],
                    request_id=request_uuid,
                    details={
                        "field": body.field,
                        "before": body.expected_before,
                        "after": after,
                        "correlation_id": correlation_id,
                        "event": ADJUSTMENT_VERIFIED_EVENT,
                    },
                ),
            )
            data = AdjustmentData(
                action_id=str(action_record.id),
                target_type="subscription",
                target_id=str(subscription.id),
                field=body.field,
                before=body.expected_before,
                after=after,
                reason=body.reason,
                actor_user_id=str(identity.user_id),
                event=ADJUSTMENT_VERIFIED_EVENT,
                replayed=False,
            )
            await support_repo.save_idempotency_record(
                session,
                tenant_id=subscription.business_id,
                operation=ADJUSTMENT_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=subscription.business_id,
                user_id=identity.user_id,
                action="administration.adjusted",
                resource_type="subscription",
                resource_id=str(subscription.id),
                details={
                    "field": body.field,
                    "before": body.expected_before,
                    "after": after,
                    "reason": body.reason,
                    "correlation_id": correlation_id,
                    "event": ADJUSTMENT_VERIFIED_EVENT,
                },
            )
        return data

    async def list_adjustments(
        self, *, identity: Identity, limit: int = 100, offset: int = 0
    ) -> AdjustmentListData:
        self._require_admin(identity)
        async with self._session_factory() as session:
            actions = await repo.list_administrative_actions(
                session, action_prefix="subscription.", limit=limit, offset=offset
            )
            total = await repo.count_administrative_actions(session, action_prefix="subscription.")
        items = [
            AdjustmentListItem(
                action_id=str(action.id),
                target_type=action.target_type,
                target_id=str(action.target_id) if action.target_id else None,
                reason=action.reason,
                actor_user_id=str(action.actor_user_id),
                details=action.details if isinstance(action.details, dict) else None,
                occurred_at=action.occurred_at,
            )
            for action in actions
        ]
        return AdjustmentListData(items=items, total=total)

    async def list_actions(
        self, *, identity: Identity, limit: int = 100, offset: int = 0
    ) -> AdminActionListData:
        self._require_admin(identity)
        async with self._session_factory() as session:
            actions = await repo.list_administrative_actions(session, limit=limit, offset=offset)
            total = await repo.count_administrative_actions(session)
        items: list[AdminActionListItem] = []
        for action in actions:
            details: dict[str, Any] | None = (
                action.details if isinstance(action.details, dict) else None
            )
            items.append(
                AdminActionListItem(
                    action_id=str(action.id),
                    action=action.action,
                    target_type=action.target_type,
                    target_id=str(action.target_id) if action.target_id else None,
                    reason=action.reason,
                    actor_user_id=str(action.actor_user_id),
                    request_id=str(action.request_id),
                    details=details,
                    occurred_at=action.occurred_at,
                )
            )
        return AdminActionListData(items=items, total=total)
