"""Tenant-scoped persistence operations for jobs, events, outbox and agent runs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.jobs.models import AgentRun, DispatchOutbox, Job, JobEvent
from oxii.modules.jobs.types import JobStatus, OutboxStatus


def utcnow() -> datetime:
    return datetime.now(UTC)


async def create_job(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    task: str,
    job_type: str,
    idempotency_key: str,
    max_attempts: int,
) -> Job:
    job = Job(
        tenant_id=tenant_id,
        user_id=user_id,
        task=task,
        job_type=job_type,
        status=JobStatus.QUEUED.value,
        idempotency_key=idempotency_key,
        attempt_count=0,
        max_attempts=max_attempts,
    )
    session.add(job)
    await session.flush()
    return job


async def create_outbox(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    event_type: str = "job.dispatch",
) -> DispatchOutbox:
    outbox = DispatchOutbox(
        job_id=job_id,
        event_type=event_type,
        status=OutboxStatus.PENDING.value,
        attempt_count=0,
    )
    session.add(outbox)
    await session.flush()
    outbox.payload = {"job_id": str(job_id), "dispatch_id": str(outbox.id)}
    return outbox


async def create_event(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    tenant_id: uuid.UUID,
    event_type: str,
    workflow_node: str | None = None,
    message: str | None = None,
    payload: dict[str, Any] | None = None,
) -> JobEvent:
    event = JobEvent(
        job_id=job_id,
        tenant_id=tenant_id,
        event_type=event_type,
        workflow_node=workflow_node,
        message=message,
        payload=payload,
    )
    session.add(event)
    await session.flush()
    return event


async def get_job_by_idempotency_key(
    session: AsyncSession, *, tenant_id: uuid.UUID, idempotency_key: str
) -> Job | None:
    result = await session.execute(
        select(Job).where(
            Job.tenant_id == tenant_id, Job.idempotency_key == idempotency_key
        )
    )
    return result.scalar_one_or_none()


async def get_job_for_tenant(
    session: AsyncSession, *, tenant_id: uuid.UUID, job_id: uuid.UUID
) -> Job | None:
    result = await session.execute(
        select(Job).where(Job.id == job_id, Job.tenant_id == tenant_id)
    )
    return result.scalar_one_or_none()


async def get_job_by_id(session: AsyncSession, job_id: uuid.UUID) -> Job | None:
    result = await session.execute(select(Job).where(Job.id == job_id))
    return result.scalar_one_or_none()


async def list_jobs(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID | None,
    status: JobStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[Job], int]:
    conditions = [Job.tenant_id == tenant_id]
    if user_id is not None:
        conditions.append(Job.user_id == user_id)
    if status is not None:
        conditions.append(Job.status == status.value)
    count_stmt = select(func.count()).select_from(Job).where(*conditions)
    total = int((await session.execute(count_stmt)).scalar_one())
    stmt = (
        select(Job)
        .where(*conditions)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return list(rows), total


async def summary_jobs(
    session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID | None
) -> dict[str, int]:
    conditions = [Job.tenant_id == tenant_id]
    if user_id is not None:
        conditions.append(Job.user_id == user_id)
    stmt = select(Job.status, func.count()).where(*conditions).group_by(Job.status)
    rows = (await session.execute(stmt)).all()
    return {str(status): int(count) for status, count in rows}


async def list_job_events(
    session: AsyncSession, *, tenant_id: uuid.UUID, job_id: uuid.UUID
) -> list[JobEvent]:
    stmt = (
        select(JobEvent)
        .where(JobEvent.tenant_id == tenant_id, JobEvent.job_id == job_id)
        .order_by(JobEvent.created_at.asc(), JobEvent.id.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def claim_job_execution(
    session: AsyncSession, *, job_id: uuid.UUID, lease_seconds: int
) -> tuple[Job | None, str | None]:
    """Atomically claim a runnable job and return the row with its fencing token.

    Claims queued/dispatching/retrying jobs, plus running jobs whose lease has
    expired when attempts remain. Returns (None, None) when another executor
    owns an active lease, the job is terminal, or attempts are exhausted.
    """
    now = utcnow()
    token = uuid.uuid4().hex
    lease_expires_at = now + timedelta(seconds=lease_seconds)
    claimable = or_(
        Job.status.in_(
            [
                JobStatus.QUEUED.value,
                JobStatus.DISPATCHING.value,
                JobStatus.RETRYING.value,
            ]
        ),
        and_(
            Job.status == JobStatus.RUNNING.value,
            Job.lease_expires_at.is_not(None),
            Job.lease_expires_at <= now,
        ),
    )
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.attempt_count < Job.max_attempts,
            claimable,
        )
        .values(
            status=JobStatus.RUNNING.value,
            attempt_count=Job.attempt_count + 1,
            execution_token=token,
            lease_expires_at=lease_expires_at,
            started_at=func.coalesce(Job.started_at, now),
            updated_at=now,
            error_code=None,
            error_summary=None,
        )
        .returning(Job)
    )
    job = (await session.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None, None
    return job, token


async def persist_completed_fenced(
    session: AsyncSession, *, job_id: uuid.UUID, execution_token: str, result: dict[str, Any]
) -> bool:
    now = utcnow()
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.execution_token == execution_token,
            Job.status == JobStatus.RUNNING.value,
        )
        .values(
            status=JobStatus.COMPLETED.value,
            result=result,
            error_code=None,
            error_summary=None,
            completed_at=now,
            updated_at=now,
            lease_expires_at=None,
            execution_token=None,
        )
    )
    result_proxy = await session.execute(stmt)
    return bool(getattr(result_proxy, "rowcount", 0))


async def persist_retry_fenced(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    execution_token: str,
    error_code: str,
    error_summary: str,
) -> bool:
    now = utcnow()
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.execution_token == execution_token,
            Job.status == JobStatus.RUNNING.value,
        )
        .values(
            status=JobStatus.RETRYING.value,
            error_code=error_code,
            error_summary=error_summary,
            updated_at=now,
            lease_expires_at=None,
            execution_token=None,
        )
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def persist_failed_fenced(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    execution_token: str,
    error_code: str,
    error_summary: str,
) -> bool:
    now = utcnow()
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.execution_token == execution_token,
            Job.status == JobStatus.RUNNING.value,
        )
        .values(
            status=JobStatus.FAILED.value,
            error_code=error_code,
            error_summary=error_summary,
            completed_at=now,
            updated_at=now,
            lease_expires_at=None,
            execution_token=None,
        )
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def transition_job_status(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    expected_from: list[str],
    target: str,
    values: dict[str, Any] | None = None,
) -> Job | None:
    now = utcnow()
    update_values: dict[str, Any] = {"status": target, "updated_at": now}
    if values:
        update_values.update(values)
    stmt = (
        update(Job)
        .where(Job.id == job_id, Job.status.in_(expected_from))
        .values(**update_values)
        .returning(Job)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_outbox_by_id(session: AsyncSession, outbox_id: uuid.UUID) -> DispatchOutbox | None:
    result = await session.execute(
        select(DispatchOutbox).where(DispatchOutbox.id == outbox_id)
    )
    return result.scalar_one_or_none()


async def claim_outbox_attempt(
    session: AsyncSession, *, outbox_id: uuid.UUID, max_attempts: int
) -> DispatchOutbox | None:
    stmt = (
        update(DispatchOutbox)
        .where(
            DispatchOutbox.id == outbox_id,
            DispatchOutbox.status.in_(
                [OutboxStatus.PENDING.value, OutboxStatus.FAILED.value]
            ),
            DispatchOutbox.attempt_count < max_attempts,
        )
        .values(attempt_count=DispatchOutbox.attempt_count + 1)
        .returning(DispatchOutbox)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def mark_outbox_dispatched(
    session: AsyncSession, *, outbox_id: uuid.UUID, attempt_count: int
) -> bool:
    stmt = (
        update(DispatchOutbox)
        .where(
            DispatchOutbox.id == outbox_id,
            DispatchOutbox.attempt_count == attempt_count,
        )
        .values(status=OutboxStatus.DISPATCHED.value, dispatched_at=utcnow())
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def mark_outbox_failed(
    session: AsyncSession, *, outbox_id: uuid.UUID, attempt_count: int
) -> bool:
    stmt = (
        update(DispatchOutbox)
        .where(
            DispatchOutbox.id == outbox_id,
            DispatchOutbox.attempt_count == attempt_count,
        )
        .values(status=OutboxStatus.FAILED.value)
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def list_recoverable_outbox(
    session: AsyncSession, *, limit: int, max_attempts: int
) -> list[DispatchOutbox]:
    stmt = (
        select(DispatchOutbox)
        .join(Job, Job.id == DispatchOutbox.job_id)
        .where(
            DispatchOutbox.status.in_(
                [OutboxStatus.PENDING.value, OutboxStatus.FAILED.value]
            ),
            DispatchOutbox.attempt_count < max_attempts,
            Job.status.in_(
                [
                    JobStatus.QUEUED.value,
                    JobStatus.DISPATCHING.value,
                    JobStatus.RETRYING.value,
                    JobStatus.DISPATCH_FAILED.value,
                ]
            ),
        )
        .order_by(DispatchOutbox.created_at.asc(), DispatchOutbox.id.asc())
        .limit(limit)
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_expired_lease_jobs(
    session: AsyncSession, *, limit: int, now: datetime
) -> list[Job]:
    stmt = (
        select(Job)
        .where(
            Job.status == JobStatus.RUNNING.value,
            Job.lease_expires_at.is_not(None),
            Job.lease_expires_at <= now,
        )
        .order_by(Job.lease_expires_at.asc(), Job.id.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    return list((await session.execute(stmt)).scalars().all())


async def recover_expired_lease_job(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    execution_token: str | None,
    attempts_remaining: bool,
    error_code: str,
    error_summary: str,
) -> bool:
    now = utcnow()
    conditions = [
        Job.id == job_id,
        Job.status == JobStatus.RUNNING.value,
        Job.lease_expires_at.is_not(None),
        Job.lease_expires_at <= now,
    ]
    if execution_token is not None:
        conditions.append(Job.execution_token == execution_token)
    if attempts_remaining:
        values: dict[str, Any] = {
            "status": JobStatus.RETRYING.value,
            "error_code": error_code,
            "error_summary": error_summary,
            "updated_at": now,
            "lease_expires_at": None,
            "execution_token": None,
        }
    else:
        values = {
            "status": JobStatus.FAILED.value,
            "error_code": error_code,
            "error_summary": error_summary,
            "updated_at": now,
            "completed_at": now,
            "lease_expires_at": None,
            "execution_token": None,
        }
    stmt = update(Job).where(*conditions).values(**values)
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def get_agent_run_by_job(session: AsyncSession, job_id: uuid.UUID) -> AgentRun | None:
    result = await session.execute(select(AgentRun).where(AgentRun.job_id == job_id))
    return result.scalar_one_or_none()


async def get_agent_runs_by_job_ids(
    session: AsyncSession, job_ids: list[uuid.UUID]
) -> dict[uuid.UUID, AgentRun]:
    if not job_ids:
        return {}
    stmt = select(AgentRun).where(AgentRun.job_id.in_(job_ids))
    rows = (await session.execute(stmt)).scalars().all()
    return {row.job_id: row for row in rows}


async def fail_exhausted_expired_lease(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    error_code: str,
    error_summary: str,
) -> bool:
    now = utcnow()
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.status == JobStatus.RUNNING.value,
            Job.lease_expires_at.is_not(None),
            Job.lease_expires_at <= now,
        )
        .values(
            status=JobStatus.FAILED.value,
            error_code=error_code,
            error_summary=error_summary,
            completed_at=now,
            updated_at=now,
            lease_expires_at=None,
            execution_token=None,
        )
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def fail_exhausted_claimable(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    error_code: str,
    error_summary: str,
) -> bool:
    now = utcnow()
    stmt = (
        update(Job)
        .where(
            Job.id == job_id,
            Job.attempt_count >= Job.max_attempts,
            Job.status.in_(
                [
                    JobStatus.QUEUED.value,
                    JobStatus.DISPATCHING.value,
                    JobStatus.RETRYING.value,
                ]
            ),
        )
        .values(
            status=JobStatus.FAILED.value,
            error_code=error_code,
            error_summary=error_summary,
            completed_at=now,
            updated_at=now,
            lease_expires_at=None,
            execution_token=None,
        )
    )
    result = await session.execute(stmt)
    return bool(getattr(result, "rowcount", 0))


async def upsert_agent_run(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    job_id: uuid.UUID,
    thread_id: str,
    graph_version: str,
    status: str = "running",
) -> AgentRun:
    existing = await get_agent_run_by_job(session, job_id)
    now = utcnow()
    if existing is not None:
        existing.status = status
        existing.graph_version = graph_version
        existing.completed_at = None
        if existing.started_at is None:
            existing.started_at = now
        return existing
    run = AgentRun(
        tenant_id=tenant_id,
        job_id=job_id,
        thread_id=thread_id,
        graph_version=graph_version,
        status=status,
        started_at=now,
    )
    session.add(run)
    await session.flush()
    return run


async def finish_agent_run(
    session: AsyncSession, *, job_id: uuid.UUID, status: str, completed: bool = True
) -> None:
    run = await get_agent_run_by_job(session, job_id)
    if run is None:
        return
    run.status = status
    run.completed_at = utcnow() if completed else None
