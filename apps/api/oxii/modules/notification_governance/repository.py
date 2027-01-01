from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import User
from oxii.modules.notification_governance.models import (
    Notification,
    NotificationIdempotencyRecord,
    NotificationPreference,
)
from oxii.modules.workspaces.models import WorkspaceMembership


class NotificationsRepository:
    async def lock_user_for_preferences(
        self,
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
    ) -> User | None:
        result = await session.execute(select(User).where(User.id == user_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_membership(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> WorkspaceMembership | None:
        result = await session.execute(
            select(WorkspaceMembership).where(
                WorkspaceMembership.tenant_id == tenant_id,
                WorkspaceMembership.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def count_unread(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> int:
        count = await session.scalar(
            select(func.count(Notification.id)).where(
                Notification.tenant_id == tenant_id,
                Notification.user_id == user_id,
                Notification.read_at.is_(None),
            )
        )
        return int(count or 0)

    async def list_notifications(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        status_filter: str | None,
        category_filter: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Notification], int]:
        conditions = [
            Notification.tenant_id == tenant_id,
            Notification.user_id == user_id,
        ]
        if status_filter == "unread":
            conditions.append(Notification.read_at.is_(None))
        elif status_filter == "read":
            conditions.append(Notification.read_at.is_not(None))
        if category_filter is not None:
            conditions.append(Notification.category == category_filter)

        total = await session.scalar(select(func.count(Notification.id)).where(*conditions))
        result = await session.execute(
            select(Notification)
            .where(*conditions)
            .order_by(desc(Notification.created_at), desc(Notification.id))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def get_notification_in_tenant(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        notification_id: uuid.UUID,
        for_update: bool = False,
    ) -> Notification | None:
        stmt = select(Notification).where(
            Notification.tenant_id == tenant_id,
            Notification.id == notification_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_notification_by_correlation(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        correlation_id: str,
    ) -> Notification | None:
        result = await session.execute(
            select(Notification)
            .where(
                Notification.tenant_id == tenant_id,
                Notification.user_id == user_id,
                Notification.correlation_id == correlation_id,
            )
            .order_by(desc(Notification.updated_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def list_preferences(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        for_update: bool = False,
    ) -> list[NotificationPreference]:
        stmt = select(NotificationPreference).where(
            NotificationPreference.tenant_id == tenant_id,
            NotificationPreference.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_preference(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        category: str,
        channel: str,
        enabled: bool,
        version: int,
        correlation_id: str,
        now: datetime,
    ) -> NotificationPreference:
        stmt = (
            pg_insert(NotificationPreference)
            .values(
                tenant_id=tenant_id,
                user_id=user_id,
                category=category,
                channel=channel,
                enabled=enabled,
                version=version,
                updated_by_user_id=user_id,
                correlation_id=correlation_id,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_update(
                index_elements=["tenant_id", "user_id", "category", "channel"],
                set_={
                    "enabled": enabled,
                    "version": version,
                    "updated_by_user_id": user_id,
                    "correlation_id": correlation_id,
                    "updated_at": now,
                },
            )
            .returning(NotificationPreference)
        )
        result = await session.execute(stmt)
        return result.scalar_one()

    async def get_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
    ) -> NotificationIdempotencyRecord | None:
        result = await session.execute(
            select(NotificationIdempotencyRecord).where(
                NotificationIdempotencyRecord.tenant_id == tenant_id,
                NotificationIdempotencyRecord.user_id == user_id,
                NotificationIdempotencyRecord.operation == operation,
                NotificationIdempotencyRecord.idempotency_key == idempotency_key,
            )
        )
        return result.scalar_one_or_none()

    async def save_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
        request_hash: str,
        response_status: int,
        response_body: dict[str, Any],
        created_at: datetime,
    ) -> NotificationIdempotencyRecord:
        record = NotificationIdempotencyRecord(
            tenant_id=tenant_id,
            user_id=user_id,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_status=response_status,
            response_body=response_body,
            created_at=created_at,
        )
        session.add(record)
        await session.flush()
        return record
