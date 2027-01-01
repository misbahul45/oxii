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
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.notification_governance.domain import (
    ALLOWED_CATEGORIES,
    AVAILABLE_CHANNELS,
    NOTIFICATION_READ_EVENT,
    PREFERENCES_UPDATED_EVENT,
    compute_request_hash,
    is_authorized_notification_role,
    is_safe_action_url,
    is_unique_violation,
    normalize_category,
    normalize_channel,
    normalize_idempotency_key,
    normalize_status_filter,
    reject_nul_bytes,
)
from oxii.modules.notification_governance.models import Notification, NotificationPreference
from oxii.modules.notification_governance.repository import NotificationsRepository
from oxii.modules.notification_governance.schemas import (
    MarkNotificationReadRequest,
    NotificationItemData,
    NotificationListData,
    NotificationPreferenceItemData,
    NotificationPreferencesData,
    NotificationPriorityLiteral,
    NotificationReadData,
    NotificationRequestLookupData,
    NotificationStatusLiteral,
    UpdateNotificationPreferencesRequest,
)
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository

MARK_READ_OPERATION = "notifications_mark_read"
UPDATE_PREFS_OPERATION = "notifications_update_preferences"
OWNER_DENIED_MESSAGE = "Requester is not authorized to access this notification"
NOTIFICATION_DENIED_MESSAGE = "Notification is unavailable or belongs to another account"


def _to_item_data(row: Notification) -> NotificationItemData:
    safe_url = row.action_url if is_safe_action_url(row.action_url) else None
    return NotificationItemData(
        id=row.id,
        tenant_id=row.tenant_id,
        user_id=row.user_id,
        category=row.category,
        channel=row.channel,
        priority=cast(NotificationPriorityLiteral, row.priority),
        title=row.title,
        body=row.body,
        action_url=safe_url,
        status=cast(NotificationStatusLiteral, row.status),
        read_at=row.read_at,
        version=row.version,
        created_at=row.created_at,
    )


class NotificationsService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        repo: NotificationsRepository | None = None,
        ownership_repo: BusinessOwnershipRepository | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._repo = repo or NotificationsRepository()
        self._ownership = ownership_repo or BusinessOwnershipRepository()

    async def _resolve_verified_business(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        persist: bool,
    ) -> tuple[uuid.UUID, str]:
        if not is_authorized_notification_role(identity.role):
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
        if not is_authorized_notification_role(role):
            raise ForbiddenError(OWNER_DENIED_MESSAGE)
        return target_tenant_id, role

    async def _classify_and_commit_ownership(self, *, identity: Identity) -> uuid.UUID:
        if not is_authorized_notification_role(identity.role):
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

    async def list_notifications(
        self,
        *,
        identity: Identity,
        status_raw: str | None = None,
        category_raw: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> NotificationListData:
        bounded_limit = max(1, min(limit, 100))
        bounded_offset = max(0, offset)
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            status_filter = normalize_status_filter(status_raw)
            category_filter = (
                normalize_category(category_raw)
                if category_raw is not None and category_raw.strip()
                else None
            )
            rows, total = await self._repo.list_notifications(
                session,
                tenant_id=target_tenant_id,
                user_id=identity.user_id,
                status_filter=status_filter,
                category_filter=category_filter,
                limit=bounded_limit,
                offset=bounded_offset,
            )
            unread_count = await self._repo.count_unread(
                session, tenant_id=target_tenant_id, user_id=identity.user_id
            )
        return NotificationListData(
            tenant_id=target_tenant_id,
            items=[_to_item_data(row) for row in rows],
            total=total,
            unread_count=unread_count,
            limit=bounded_limit,
            offset=bounded_offset,
        )

    async def lookup_request(
        self,
        *,
        identity: Identity,
        request_id: str,
    ) -> NotificationRequestLookupData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            cleaned = reject_nul_bytes(request_id, "request_id").strip()
            if not cleaned or len(cleaned) > 128:
                raise AppError(ErrorCode.VALIDATION_ERROR, "Request ID must be non-empty", 422)
            row = await self._repo.get_notification_by_correlation(
                session,
                tenant_id=target_tenant_id,
                user_id=identity.user_id,
                correlation_id=cleaned,
            )
        if row is None:
            return NotificationRequestLookupData(found=False, notification=None)
        return NotificationRequestLookupData(found=True, notification=_to_item_data(row))

    async def mark_as_read(
        self,
        *,
        identity: Identity,
        body: MarkNotificationReadRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> NotificationReadData:
        await self._classify_and_commit_ownership(identity=identity)

        key = normalize_idempotency_key(idempotency_key)
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        digest = compute_request_hash(
            MARK_READ_OPERATION,
            str(body.notification_id),
            body.expected_version,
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
                    user_id=identity.user_id,
                    operation=MARK_READ_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    replayed = NotificationReadData.model_validate(existing_idem.response_body)
                    return replayed.model_copy(update={"replayed": True})

                notification = await self._repo.get_notification_in_tenant(
                    session,
                    tenant_id=target_tenant_id,
                    notification_id=body.notification_id,
                    for_update=True,
                )
                if notification is None or notification.user_id != identity.user_id:
                    raise ForbiddenError(NOTIFICATION_DENIED_MESSAGE)

                if notification.version != body.expected_version:
                    raise VersionConflictError(
                        "Notification was updated by another request "
                        f"(current version {notification.version}); reload and retry"
                    )

                changed = False
                if notification.read_at is None:
                    notification.status = "read"
                    notification.read_at = now
                    notification.version += 1
                    notification.correlation_id = cleaned_correlation
                    notification.updated_at = now
                    changed = True
                    await session.flush()

                    await create_audit_log(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        action=NOTIFICATION_READ_EVENT,
                        resource_type="notification",
                        resource_id=str(notification.id),
                        details={
                            "version": notification.version,
                            "category": notification.category,
                            "actor_role": role,
                            "correlation_id": cleaned_correlation,
                        },
                    )

                unread_count = await self._repo.count_unread(
                    session, tenant_id=target_tenant_id, user_id=identity.user_id
                )
                response_data = NotificationReadData(
                    notification=_to_item_data(notification),
                    unread_count=unread_count,
                    status="read",
                    event_name=NOTIFICATION_READ_EVENT,
                    correlation_id=cleaned_correlation,
                    changed=changed,
                    replayed=False,
                )
                await self._repo.save_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=MARK_READ_OPERATION,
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
            async with self._session_factory() as session, session.begin():
                target_tenant_id, _ = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                existing = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=MARK_READ_OPERATION,
                    idempotency_key=key,
                )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError() from exc
                replayed = NotificationReadData.model_validate(existing.response_body)
                return replayed.model_copy(update={"replayed": True})
            raise VersionConflictError(
                "Notification was updated by another request; reload and retry"
            ) from exc

    async def get_preferences(self, *, identity: Identity) -> NotificationPreferencesData:
        async with self._session_factory() as session, session.begin():
            target_tenant_id, _ = await self._resolve_verified_business(
                session, identity=identity, persist=False
            )
            rows = await self._repo.list_preferences(
                session, tenant_id=target_tenant_id, user_id=identity.user_id
            )
        return self._build_preferences_payload(
            tenant_id=target_tenant_id,
            user_id=identity.user_id,
            rows=rows,
        )

    async def update_preferences(
        self,
        *,
        identity: Identity,
        body: UpdateNotificationPreferencesRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> NotificationPreferencesData:
        await self._classify_and_commit_ownership(identity=identity)

        key = normalize_idempotency_key(idempotency_key)
        cleaned_correlation = correlation_id.strip()[:128] or str(uuid.uuid4())
        normalized_items: list[tuple[str, str, bool]] = []
        seen_pairs: set[tuple[str, str]] = set()
        for item in body.preferences:
            category = normalize_category(item.category)
            channel = normalize_channel(item.channel)
            pair = (category, channel)
            if pair in seen_pairs:
                raise AppError(
                    ErrorCode.VALIDATION_ERROR,
                    "Duplicate notification category and channel entry",
                    422,
                )
            seen_pairs.add(pair)
            normalized_items.append((category, channel, item.enabled))

        normalized_items.sort(key=lambda entry: (entry[0], entry[1]))
        digest = compute_request_hash(
            UPDATE_PREFS_OPERATION,
            normalized_items,
            body.expected_version,
        )

        try:
            async with self._session_factory() as session, session.begin():
                target_tenant_id, role = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                await self._repo.lock_user_for_preferences(session, user_id=identity.user_id)
                now = datetime.now(UTC)
                existing_idem = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=UPDATE_PREFS_OPERATION,
                    idempotency_key=key,
                )
                if existing_idem is not None:
                    if existing_idem.request_hash != digest:
                        raise IdempotencyConflictError()
                    replayed = NotificationPreferencesData.model_validate(
                        existing_idem.response_body
                    )
                    return replayed.model_copy(update={"replayed": True})

                current_rows = await self._repo.list_preferences(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    for_update=True,
                )
                current_version = max((row.version for row in current_rows), default=1)
                if current_rows and body.expected_version is None:
                    raise VersionConflictError(
                        "expected_version is required when updating existing preferences"
                    )
                if body.expected_version is not None and current_version != body.expected_version:
                    raise VersionConflictError(
                        "Notification preferences were updated by another request "
                        f"(current version {current_version}); reload and retry"
                    )
                next_version = current_version + 1
                for category, channel, enabled in normalized_items:
                    await self._repo.upsert_preference(
                        session,
                        tenant_id=target_tenant_id,
                        user_id=identity.user_id,
                        category=category,
                        channel=channel,
                        enabled=enabled,
                        version=next_version,
                        correlation_id=cleaned_correlation,
                        now=now,
                    )

                await create_audit_log(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    action=PREFERENCES_UPDATED_EVENT,
                    resource_type="notification_preferences",
                    resource_id=str(identity.user_id),
                    details={
                        "version": next_version,
                        "updated_count": len(normalized_items),
                        "actor_role": role,
                        "correlation_id": cleaned_correlation,
                    },
                )

                updated_rows = await self._repo.list_preferences(
                    session, tenant_id=target_tenant_id, user_id=identity.user_id
                )
                response_data = self._build_preferences_payload(
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    rows=updated_rows,
                    event_name=PREFERENCES_UPDATED_EVENT,
                    correlation_id=cleaned_correlation,
                )
                await self._repo.save_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=UPDATE_PREFS_OPERATION,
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
            async with self._session_factory() as session, session.begin():
                target_tenant_id, _ = await self._resolve_verified_business(
                    session, identity=identity, persist=False
                )
                existing = await self._repo.get_idempotency(
                    session,
                    tenant_id=target_tenant_id,
                    user_id=identity.user_id,
                    operation=UPDATE_PREFS_OPERATION,
                    idempotency_key=key,
                )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError() from exc
                replayed = NotificationPreferencesData.model_validate(existing.response_body)
                return replayed.model_copy(update={"replayed": True})
            raise VersionConflictError(
                "Notification preferences were updated by another request; reload and retry"
            ) from exc

    def _build_preferences_payload(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        rows: list[NotificationPreference],
        event_name: str | None = None,
        correlation_id: str | None = None,
    ) -> NotificationPreferencesData:
        row_map = {(row.category, row.channel): row for row in rows}
        version = max((int(row.version) for row in rows), default=1)
        items: list[NotificationPreferenceItemData] = []
        for category in ALLOWED_CATEGORIES:
            for channel in AVAILABLE_CHANNELS:
                row = row_map.get((category, channel))
                items.append(
                    NotificationPreferenceItemData(
                        category=category,
                        channel=channel,
                        enabled=bool(row.enabled) if row is not None else True,
                        version=int(row.version) if row is not None else 1,
                        updated_at=row.updated_at if row is not None else None,
                    )
                )
        return NotificationPreferencesData(
            tenant_id=tenant_id,
            user_id=user_id,
            version=version,
            items=items,
            available_channels=list(AVAILABLE_CHANNELS),
            event_name=event_name,
            correlation_id=correlation_id,
            replayed=False,
        )
