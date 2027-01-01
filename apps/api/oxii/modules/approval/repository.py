from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import and_, desc, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.approval.models import (
    ApprovalDecision,
    ApprovalIdempotencyRecord,
    ApprovalRequest,
)
from oxii.modules.workspaces.models import WorkspaceMembership


class ApprovalRepository:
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

    async def list_requests(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        status_filter: str | None,
        now: datetime,
        limit: int,
        offset: int,
    ) -> tuple[list[ApprovalRequest], int, int]:
        effective_expiry = func.least(
            ApprovalRequest.expires_at,
            ApprovalRequest.created_at + text("INTERVAL '24 hours'"),
        )
        conditions = [ApprovalRequest.tenant_id == tenant_id]
        if status_filter == "pending":
            conditions.extend([ApprovalRequest.status == "pending", effective_expiry > now])
        elif status_filter == "expired":
            conditions.append(
                or_(
                    ApprovalRequest.status == "expired",
                    and_(ApprovalRequest.status == "pending", effective_expiry <= now),
                )
            )
        elif status_filter is not None:
            conditions.append(ApprovalRequest.status == status_filter)
        total = await session.scalar(select(func.count(ApprovalRequest.id)).where(*conditions))
        pending_count = await session.scalar(
            select(func.count(ApprovalRequest.id)).where(
                ApprovalRequest.tenant_id == tenant_id,
                ApprovalRequest.status == "pending",
                effective_expiry > now,
            )
        )
        result = await session.execute(
            select(ApprovalRequest)
            .where(*conditions)
            .order_by(desc(ApprovalRequest.created_at), desc(ApprovalRequest.id))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), int(total or 0), int(pending_count or 0)

    async def get_request_by_id(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        approval_id: uuid.UUID,
        for_update: bool = False,
    ) -> ApprovalRequest | None:
        stmt = select(ApprovalRequest).where(
            ApprovalRequest.tenant_id == tenant_id,
            ApprovalRequest.id == approval_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def append_decision(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        approval_request_id: uuid.UUID,
        decided_by_user_id: uuid.UUID,
        decision: str,
        payload_version: int,
        payload_hash: str,
        policy_version: str,
        request_version: int,
        reason: str | None,
        reauthenticated_at: datetime | None,
        event_name: str,
        correlation_id: str,
        outcome_status: str,
        decided_at: datetime,
    ) -> ApprovalDecision:
        row = ApprovalDecision(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            approval_request_id=approval_request_id,
            decided_by_user_id=decided_by_user_id,
            decision=decision,
            payload_version=payload_version,
            payload_hash=payload_hash,
            policy_version=policy_version,
            request_version=request_version,
            reason=reason,
            reauthenticated_at=reauthenticated_at,
            event_name=event_name,
            correlation_id=correlation_id,
            outcome_status=outcome_status,
            decided_at=decided_at,
            created_at=decided_at,
        )
        session.add(row)
        await session.flush()
        return row

    async def get_decision_by_id(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        decision_id: uuid.UUID,
    ) -> ApprovalDecision | None:
        result = await session.execute(
            select(ApprovalDecision).where(
                ApprovalDecision.tenant_id == tenant_id,
                ApprovalDecision.id == decision_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_recent_decisions(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        limit: int = 20,
    ) -> list[tuple[ApprovalDecision, str, str]]:
        result = await session.execute(
            select(ApprovalDecision, ApprovalRequest.title, ApprovalRequest.summary)
            .join(ApprovalRequest, ApprovalRequest.id == ApprovalDecision.approval_request_id)
            .where(ApprovalDecision.tenant_id == tenant_id)
            .order_by(desc(ApprovalDecision.decided_at))
            .limit(limit)
        )
        return [(row[0], row[1], row[2]) for row in result.all()]

    async def get_decision_by_correlation(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        correlation_id: str,
    ) -> ApprovalDecision | None:
        result = await session.execute(
            select(ApprovalDecision)
            .where(
                ApprovalDecision.tenant_id == tenant_id,
                ApprovalDecision.correlation_id == correlation_id,
            )
            .order_by(desc(ApprovalDecision.decided_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
    ) -> ApprovalIdempotencyRecord | None:
        result = await session.execute(
            select(ApprovalIdempotencyRecord).where(
                ApprovalIdempotencyRecord.tenant_id == tenant_id,
                ApprovalIdempotencyRecord.user_id == user_id,
                ApprovalIdempotencyRecord.operation == operation,
                ApprovalIdempotencyRecord.idempotency_key == idempotency_key,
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
    ) -> ApprovalIdempotencyRecord:
        record = ApprovalIdempotencyRecord(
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
