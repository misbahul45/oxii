from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.settings_security.domain import DEFAULT_POLICY_VERSION, ConsentDecision
from oxii.modules.settings_security.models import (
    ConsentIdempotencyRecord,
    ConsentRecord,
    ConsentState,
)
from oxii.modules.workspaces.models import WorkspaceMembership


class SettingsSecurityRepository:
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

    async def list_states(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
    ) -> list[ConsentState]:
        result = await session.execute(
            select(ConsentState)
            .where(ConsentState.tenant_id == tenant_id)
            .order_by(ConsentState.purpose.asc())
        )
        return list(result.scalars().all())

    async def get_state(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        purpose: str,
    ) -> ConsentState | None:
        result = await session.execute(
            select(ConsentState).where(
                ConsentState.tenant_id == tenant_id,
                ConsentState.purpose == purpose,
            )
        )
        return result.scalar_one_or_none()

    async def get_or_create_locked_state(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        purpose: str,
        now: datetime,
    ) -> ConsentState:
        stmt = (
            pg_insert(ConsentState)
            .values(
                tenant_id=tenant_id,
                purpose=purpose,
                policy_version=DEFAULT_POLICY_VERSION,
                decision=ConsentDecision.GRANTED.value,
                version=1,
                last_record_id=None,
                decided_by_user_id=None,
                decided_at=now,
                withdrawn_at=None,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=["tenant_id", "purpose"])
        )
        await session.execute(stmt)
        result = await session.execute(
            select(ConsentState)
            .where(
                ConsentState.tenant_id == tenant_id,
                ConsentState.purpose == purpose,
            )
            .with_for_update()
        )
        return result.scalar_one()

    async def list_records(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        limit: int = 50,
    ) -> list[ConsentRecord]:
        result = await session.execute(
            select(ConsentRecord)
            .where(ConsentRecord.tenant_id == tenant_id)
            .order_by(desc(ConsentRecord.decided_at), desc(ConsentRecord.version))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_record_by_id(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        record_id: uuid.UUID,
    ) -> ConsentRecord | None:
        result = await session.execute(
            select(ConsentRecord).where(
                ConsentRecord.tenant_id == tenant_id,
                ConsentRecord.id == record_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_record_by_correlation(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        correlation_id: str,
    ) -> ConsentRecord | None:
        result = await session.execute(
            select(ConsentRecord)
            .where(
                ConsentRecord.tenant_id == tenant_id,
                ConsentRecord.correlation_id == correlation_id,
            )
            .order_by(desc(ConsentRecord.decided_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def append_record(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        purpose: str,
        policy_version: str,
        decision: str,
        version: int,
        reason: str | None,
        event_name: str,
        correlation_id: str,
        decided_at: datetime,
        withdrawn_at: datetime | None,
    ) -> ConsentRecord:
        entry = ConsentRecord(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            purpose=purpose,
            policy_version=policy_version,
            decision=decision,
            version=version,
            reason=reason,
            event_name=event_name,
            correlation_id=correlation_id,
            decided_at=decided_at,
            withdrawn_at=withdrawn_at,
            created_at=decided_at,
            updated_at=decided_at,
        )
        session.add(entry)
        await session.flush()
        return entry

    async def get_idempotency(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        operation: str,
        idempotency_key: str,
    ) -> ConsentIdempotencyRecord | None:
        result = await session.execute(
            select(ConsentIdempotencyRecord).where(
                ConsentIdempotencyRecord.tenant_id == tenant_id,
                ConsentIdempotencyRecord.operation == operation,
                ConsentIdempotencyRecord.idempotency_key == idempotency_key,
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
    ) -> ConsentIdempotencyRecord:
        entry = ConsentIdempotencyRecord(
            tenant_id=tenant_id,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_status=response_status,
            response_body=response_body,
            created_at=created_at,
        )
        session.add(entry)
        await session.flush()
        return entry
