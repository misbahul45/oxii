from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.automation_policy.models import (
    AutomationPolicy,
    PolicyIdempotencyRecord,
    PolicyVersion,
)
from oxii.modules.workspaces.models import WorkspaceMembership


class AutomationPolicyRepository:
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

    async def get_policy_by_key(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_key: str,
        for_update: bool = False,
    ) -> AutomationPolicy | None:
        stmt = select(AutomationPolicy).where(
            AutomationPolicy.tenant_id == tenant_id,
            AutomationPolicy.policy_key == policy_key,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_policy_by_id(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
        for_update: bool = False,
    ) -> AutomationPolicy | None:
        stmt = select(AutomationPolicy).where(
            AutomationPolicy.tenant_id == tenant_id,
            AutomationPolicy.id == policy_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_policy(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_key: str,
        name: str,
        created_by_user_id: uuid.UUID,
        now: datetime,
    ) -> AutomationPolicy:
        policy = AutomationPolicy(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            policy_key=policy_key,
            name=name,
            active_version_id=None,
            version=1,
            created_by_user_id=created_by_user_id,
            created_at=now,
            updated_at=now,
        )
        session.add(policy)
        await session.flush()
        return policy

    async def get_active_version(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
        for_update: bool = False,
    ) -> PolicyVersion | None:
        stmt = select(PolicyVersion).where(
            PolicyVersion.tenant_id == tenant_id,
            PolicyVersion.policy_id == policy_id,
            PolicyVersion.status == "active",
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_version_by_id(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
        revision_id: uuid.UUID,
        for_update: bool = False,
    ) -> PolicyVersion | None:
        stmt = select(PolicyVersion).where(
            PolicyVersion.tenant_id == tenant_id,
            PolicyVersion.policy_id == policy_id,
            PolicyVersion.id == revision_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_next_revision_number(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
    ) -> int:
        current = await session.scalar(
            select(func.max(PolicyVersion.revision_number)).where(
                PolicyVersion.tenant_id == tenant_id,
                PolicyVersion.policy_id == policy_id,
            )
        )
        return int(current or 0) + 1

    async def list_versions(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[PolicyVersion], int]:
        total = await session.scalar(
            select(func.count(PolicyVersion.id)).where(
                PolicyVersion.tenant_id == tenant_id,
                PolicyVersion.policy_id == policy_id,
            )
        )
        result = await session.execute(
            select(PolicyVersion)
            .where(
                PolicyVersion.tenant_id == tenant_id,
                PolicyVersion.policy_id == policy_id,
            )
            .order_by(desc(PolicyVersion.revision_number))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create_version(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        policy_id: uuid.UUID,
        revision_number: int,
        status: str,
        spending_limit_amount: Decimal,
        currency: str,
        requires_approval_above: Decimal,
        max_actions_per_day: int,
        emergency_stop: bool,
        reason: str | None,
        event_name: str,
        correlation_id: str,
        created_by_user_id: uuid.UUID,
        activated_by_user_id: uuid.UUID | None,
        activated_at: datetime | None,
        now: datetime,
    ) -> PolicyVersion:
        version = PolicyVersion(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            policy_id=policy_id,
            revision_number=revision_number,
            status=status,
            spending_limit_amount=spending_limit_amount,
            currency=currency,
            requires_approval_above=requires_approval_above,
            max_actions_per_day=max_actions_per_day,
            emergency_stop=emergency_stop,
            reason=reason,
            event_name=event_name,
            correlation_id=correlation_id,
            created_by_user_id=created_by_user_id,
            activated_by_user_id=activated_by_user_id,
            activated_at=activated_at,
            superseded_at=None,
            created_at=now,
            updated_at=now,
        )
        session.add(version)
        await session.flush()
        return version

    async def get_version_by_correlation(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        correlation_id: str,
    ) -> PolicyVersion | None:
        result = await session.execute(
            select(PolicyVersion)
            .where(
                PolicyVersion.tenant_id == tenant_id,
                or_(
                    PolicyVersion.correlation_id == correlation_id,
                    PolicyVersion.activation_correlation_id == correlation_id,
                ),
            )
            .order_by(desc(PolicyVersion.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
    ) -> PolicyIdempotencyRecord | None:
        result = await session.execute(
            select(PolicyIdempotencyRecord).where(
                PolicyIdempotencyRecord.tenant_id == tenant_id,
                PolicyIdempotencyRecord.operation == operation,
                PolicyIdempotencyRecord.idempotency_key == idempotency_key,
            )
        )
        return result.scalar_one_or_none()

    async def save_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
        request_hash: str,
        response_status: int,
        response_body: dict[str, Any],
        created_at: datetime,
    ) -> PolicyIdempotencyRecord:
        record = PolicyIdempotencyRecord(
            tenant_id=tenant_id,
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
