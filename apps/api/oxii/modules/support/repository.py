from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.support.models import (
    SupportIdempotencyRecord,
    SupportMessage,
    SupportRequest,
)


async def get_idempotency_record(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    operation: str,
    idempotency_key: str,
) -> SupportIdempotencyRecord | None:
    return await session.get(SupportIdempotencyRecord, (tenant_id, operation, idempotency_key))


async def save_idempotency_record(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    operation: str,
    idempotency_key: str,
    request_hash: str,
    response_status: int,
    response_body: dict[str, Any],
) -> None:
    session.add(
        SupportIdempotencyRecord(
            tenant_id=tenant_id,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_status=response_status,
            response_body=response_body,
        )
    )
    await session.flush()


async def get_request_by_incident_code(
    session: AsyncSession, *, incident_code: str
) -> SupportRequest | None:
    result = await session.execute(
        select(SupportRequest).where(SupportRequest.incident_code == incident_code)
    )
    return result.scalar_one_or_none()


async def get_request_by_id(
    session: AsyncSession, *, request_id: uuid.UUID
) -> SupportRequest | None:
    return await session.get(SupportRequest, request_id)


async def get_request_locked(
    session: AsyncSession, *, tenant_id: uuid.UUID, request_id: uuid.UUID
) -> SupportRequest | None:
    result = await session.execute(
        select(SupportRequest)
        .where(SupportRequest.tenant_id == tenant_id, SupportRequest.id == request_id)
        .with_for_update()
    )
    return result.scalar_one_or_none()


async def create_request(session: AsyncSession, request: SupportRequest) -> SupportRequest:
    session.add(request)
    await session.flush()
    return request


def _list_query(
    *, tenant_id: uuid.UUID, requester_user_id: uuid.UUID | None
) -> Select[SupportRequest]:
    query = select(SupportRequest).where(SupportRequest.tenant_id == tenant_id)
    if requester_user_id is not None:
        query = query.where(SupportRequest.requester_user_id == requester_user_id)
    return query.order_by(SupportRequest.opened_at.desc(), SupportRequest.created_at.desc())


async def list_requests(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    requester_user_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[SupportRequest]:
    result = await session.execute(
        _list_query(tenant_id=tenant_id, requester_user_id=requester_user_id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_requests(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    requester_user_id: uuid.UUID | None = None,
) -> int:
    query = (
        select(func.count())
        .select_from(SupportRequest)
        .where(SupportRequest.tenant_id == tenant_id)
    )
    if requester_user_id is not None:
        query = query.where(SupportRequest.requester_user_id == requester_user_id)
    return int((await session.execute(query)).scalar_one())


async def granted_tickets(
    session: AsyncSession,
    *,
    scope: list[tuple[uuid.UUID, uuid.UUID, uuid.UUID]],
    limit: int,
    offset: int,
) -> tuple[list[SupportRequest], int]:
    if not scope:
        return [], 0
    allowed = tuple_(
        SupportRequest.tenant_id, SupportRequest.requester_user_id, SupportRequest.id
    ).in_(scope)
    total = await session.scalar(select(func.count()).select_from(SupportRequest).where(allowed))
    query = (
        select(SupportRequest)
        .where(allowed)
        .order_by(SupportRequest.created_at.desc(), SupportRequest.id)
        .offset(offset)
        .limit(limit)
    )
    return list(await session.scalars(query)), total or 0


async def add_message(session: AsyncSession, message: SupportMessage) -> SupportMessage:
    session.add(message)
    await session.flush()
    return message


async def list_messages(
    session: AsyncSession, *, tenant_id: uuid.UUID, request_id: uuid.UUID
) -> list[SupportMessage]:
    result = await session.execute(
        select(SupportMessage)
        .where(SupportMessage.tenant_id == tenant_id, SupportMessage.request_id == request_id)
        .order_by(SupportMessage.created_at.asc(), SupportMessage.id.asc())
    )
    return list(result.scalars().all())


async def count_messages(session: AsyncSession, *, request_id: uuid.UUID) -> int:
    return int(
        (
            await session.execute(
                select(func.count())
                .select_from(SupportMessage)
                .where(SupportMessage.request_id == request_id)
            )
        ).scalar_one()
    )


async def list_message_bodies(
    session: AsyncSession, *, tenant_id: uuid.UUID, request_id: uuid.UUID
) -> list[str]:
    result = await session.execute(
        select(SupportMessage.body).where(
            SupportMessage.tenant_id == tenant_id, SupportMessage.request_id == request_id
        )
    )
    return [row[0] for row in result.all()]


async def touch_request_version(
    session: AsyncSession, request: SupportRequest, *, now: datetime
) -> None:
    request.version += 1
    request.updated_at = now
    await session.flush()
