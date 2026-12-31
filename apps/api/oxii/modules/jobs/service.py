"""Job submission, durable outbox dispatch, fenced execution and recovery."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode, JobNotFoundError, RateLimitedError
from oxii.core.logging import get_logger
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ReasoningProvider
from oxii.infrastructure.qstash.base import JobDispatcher
from oxii.infrastructure.redis.service import RedisService
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.jobs import repository as repo
from oxii.modules.jobs.models import AgentRun, Job
from oxii.modules.jobs.policies import (
    InvalidJobTransition,
    assert_transition,
    can_access_job,
    is_terminal,
)
from oxii.modules.jobs.schemas import (
    JobCheckpointInfo,
    JobDetail,
    JobErrorInfo,
    JobEventItem,
    JobEventsData,
    JobListData,
    JobSummaryData,
    JobTimingInfo,
)
from oxii.modules.jobs.types import JobStatus, JobType
from oxii.modules.orchestration.checkpoint import CheckpointerFactory
from oxii.modules.orchestration.context import AgentExecutionContext, JobIdentity
from oxii.modules.orchestration.graph import (
    build_graph,
    graph_config,
    initial_state,
)
from oxii.modules.orchestration.state import (
    GRAPH_VERSION,
    AgentState,
    EventRecorder,
)
from oxii.modules.orchestration.usage import UsageProvider, can_retry_job

MAX_IDEMPOTENCY_KEY_LENGTH = 200


@dataclass(frozen=True, slots=True)
class JobSubmission:
    job_id: uuid.UUID
    status: JobStatus
    duplicate: bool


@dataclass(frozen=True, slots=True)
class ExecutionOutcome:
    job_id: uuid.UUID
    status: JobStatus
    execution: str


@dataclass(frozen=True, slots=True)
class RecoverCounts:
    outbox_recovered: int
    outbox_failed: int
    leases_recovered: int
    leases_failed: int


class DatabaseEventRecorder:
    """Persists workflow events in short independent transactions."""

    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        job_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> None:
        self._session_factory = session_factory
        self._job_id = job_id
        self._tenant_id = tenant_id
        self._logger = get_logger("oxii.jobs.events")

    async def record(
        self,
        *,
        event_type: str,
        workflow_node: str | None = None,
        message: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        try:
            async with self._session_factory() as session, session.begin():
                await repo.create_event(
                    session,
                    job_id=self._job_id,
                    tenant_id=self._tenant_id,
                    event_type=event_type,
                    workflow_node=workflow_node,
                    message=message,
                    payload=payload,
                )
        except Exception as exc:
            self._logger.warning(
                "job_event_persist_failed",
                job_id=str(self._job_id),
                error_type=type(exc).__name__,
            )


def _short_error(message: str) -> str:
    compact = " ".join(message.split())
    return compact[:500]


def build_job_detail(job: Job, run: AgentRun | None) -> JobDetail:
    error = (
        JobErrorInfo(code=job.error_code, message=job.error_summary or job.error_code)
        if job.error_code
        else None
    )
    checkpoint = (
        JobCheckpointInfo(
            thread_id=run.thread_id,
            graph_version=run.graph_version,
            run_id=run.id,
            status=run.status,
        )
        if run is not None
        else None
    )
    duration_ms: int | None = None
    if job.started_at is not None and job.completed_at is not None:
        duration_ms = max(0, int((job.completed_at - job.started_at).total_seconds() * 1000))
    return JobDetail(
        job_id=job.id,
        task=job.task,
        job_type=job.job_type,
        status=JobStatus(job.status),
        attempt_count=job.attempt_count,
        max_attempts=job.max_attempts,
        created_at=job.created_at,
        updated_at=job.updated_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        result=job.result,
        error=error,
        checkpoint=checkpoint,
        timing=JobTimingInfo(
            duration_ms=duration_ms,
            attempt_count=job.attempt_count,
            max_attempts=job.max_attempts,
        ),
    )


class JobService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        redis: RedisService,
        dispatcher: JobDispatcher,
        provider: ReasoningProvider,
        checkpointer_factory: CheckpointerFactory,
        usage: UsageProvider | None = None,
        resolve_agent_context: Callable[[JobIdentity], Awaitable[AgentExecutionContext]]
        | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._redis = redis
        self._dispatcher = dispatcher
        self._provider = provider
        self._usage = usage
        self._resolve_agent_context = resolve_agent_context
        self._checkpointers = checkpointer_factory
        self._logger = get_logger("oxii.jobs")

    async def submit_job(
        self,
        *,
        identity: Identity,
        task: str,
        idempotency_key: str,
        job_type: str = JobType.AGENT_RUN.value,
    ) -> JobSubmission:
        normalized_task = task.strip()
        if not normalized_task:
            raise AppError(ErrorCode.VALIDATION_ERROR, "Task must not be empty", 422)
        if len(normalized_task) > self._settings.job_max_task_chars:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                f"Task exceeds maximum length of {self._settings.job_max_task_chars} characters",
                422,
            )
        key = idempotency_key.strip()
        if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                "Idempotency-Key must be a non-empty value of at most 200 characters",
                422,
            )
        await self._enforce_rate_limit(identity)

        existing = await self._find_by_idempotency_key(identity.tenant_id, key)
        if existing is not None:
            return self._resolve_existing(existing, normalized_task, identity)

        outbox_id: uuid.UUID | None = None
        job_id: uuid.UUID | None = None
        created_status = JobStatus.QUEUED
        try:
            async with self._session_factory() as session, session.begin():
                job = await repo.create_job(
                    session,
                    tenant_id=identity.tenant_id,
                    user_id=identity.user_id,
                    task=normalized_task,
                    job_type=job_type,
                    idempotency_key=key,
                    max_attempts=self._settings.job_max_attempts,
                )
                outbox = await repo.create_outbox(session, job_id=job.id)
                await repo.create_event(
                    session,
                    job_id=job.id,
                    tenant_id=identity.tenant_id,
                    event_type="job_created",
                    message="Job accepted and queued",
                    payload={"job_type": job_type, "status": JobStatus.QUEUED.value},
                )
                await create_audit_log(
                    session,
                    tenant_id=identity.tenant_id,
                    user_id=identity.user_id,
                    action="job.created",
                    resource_type="job",
                    resource_id=str(job.id),
                    details={"job_type": job_type},
                )
                job_id = job.id
                outbox_id = outbox.id
                created_status = JobStatus(job.status)
        except IntegrityError:
            raced = await self._find_by_idempotency_key(identity.tenant_id, key)
            if raced is None:
                raise
            return self._resolve_existing(raced, normalized_task, identity)

        if job_id is None or outbox_id is None:
            raise AppError(
                ErrorCode.INTERNAL_ERROR,
                "Job ID or outbox ID is None",
                500,
            )
        await self._refresh_job_cache(tenant_id=identity.tenant_id, job_id=job_id)
        try:
            await self.dispatch_outbox(outbox_id)
        except Exception as exc:
            self._logger.warning(
                "job_dispatch_unexpected_error",
                job_id=str(job_id),
                error_type=type(exc).__name__,
            )
        return JobSubmission(job_id=job_id, status=created_status, duplicate=False)

    def _resolve_existing(
        self, job: Job, normalized_task: str, identity: Identity
    ) -> JobSubmission:
        if not can_access_job(
            role=identity.role, user_id=identity.user_id, job_user_id=job.user_id
        ):
            raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, "Idempotency-Key is unavailable", 409)
        if job.task != normalized_task:
            raise AppError(
                ErrorCode.IDEMPOTENCY_CONFLICT,
                "Idempotency-Key was already used with a different task",
                409,
            )
        return JobSubmission(job_id=job.id, status=JobStatus(job.status), duplicate=True)

    async def _find_by_idempotency_key(self, tenant_id: uuid.UUID, key: str) -> Job | None:
        async with self._session_factory() as session:
            return await repo.get_job_by_idempotency_key(
                session, tenant_id=tenant_id, idempotency_key=key
            )

    async def _enforce_rate_limit(self, identity: Identity) -> None:
        key = self._redis.keys.rate(identity.tenant_id, identity.user_id)
        count = await self._redis.increment(key, ttl_seconds=60)
        if count is None:
            self._logger.warning("rate_limit_redis_unavailable", tenant_id=str(identity.tenant_id))
            return
        if count > self._settings.job_rate_limit_per_minute:
            raise RateLimitedError()

    async def dispatch_outbox(self, outbox_id: uuid.UUID) -> str:
        job_id: uuid.UUID
        attempt_count: int
        try:
            async with self._session_factory() as session, session.begin():
                outbox = await repo.get_outbox_by_id(session, outbox_id)
                if outbox is None:
                    return "skipped"
                if outbox.status == "dispatched":
                    return "skipped"
                job = await repo.get_job_by_id(session, outbox.job_id)
                if job is None:
                    return "skipped"
                if is_terminal(job.status):
                    await repo.mark_outbox_dispatched(
                        session, outbox_id=outbox.id, attempt_count=outbox.attempt_count
                    )
                    return "skipped"
                claimed = await repo.claim_outbox_attempt(
                    session,
                    outbox_id=outbox.id,
                    max_attempts=self._settings.job_max_attempts,
                )
                if claimed is None:
                    return "skipped"
                current = JobStatus(job.status)
                if current is JobStatus.DISPATCHING:
                    pass
                elif current in {
                    JobStatus.QUEUED,
                    JobStatus.DISPATCH_FAILED,
                    JobStatus.RETRYING,
                }:
                    try:
                        assert_transition(current, JobStatus.DISPATCHING)
                    except InvalidJobTransition:
                        return "skipped"
                    transitioned = await repo.transition_job_status(
                        session,
                        job_id=job.id,
                        expected_from=[current.value],
                        target=JobStatus.DISPATCHING.value,
                        values={"error_code": None, "error_summary": None},
                    )
                    if transitioned is None:
                        return "skipped"
                    job = transitioned
                elif current is JobStatus.RUNNING:
                    await repo.mark_outbox_dispatched(
                        session, outbox_id=claimed.id, attempt_count=claimed.attempt_count
                    )
                    return "skipped"
                else:
                    return "skipped"
                job_id = job.id
                attempt_count = claimed.attempt_count
        except Exception:
            raise

        try:
            await self._dispatcher.publish(job_id=str(job_id), dispatch_id=str(outbox_id))
        except Exception as exc:
            self._logger.warning(
                "job_dispatch_failed",
                job_id=str(job_id),
                dispatch_id=str(outbox_id),
                error_type=type(exc).__name__,
            )
            tenant_id = await self._mark_dispatch_failed(
                outbox_id=outbox_id, job_id=job_id, attempt_count=attempt_count
            )
            if tenant_id is not None:
                await self._refresh_job_cache(tenant_id=tenant_id, job_id=job_id)
            return "failed"

        tenant_id = await self._mark_dispatch_dispatched(
            outbox_id=outbox_id, job_id=job_id, attempt_count=attempt_count
        )
        if tenant_id is not None:
            await self._refresh_job_cache(tenant_id=tenant_id, job_id=job_id)
        return "dispatched"

    async def _mark_dispatch_dispatched(
        self, *, outbox_id: uuid.UUID, job_id: uuid.UUID, attempt_count: int
    ) -> uuid.UUID | None:
        async with self._session_factory() as session, session.begin():
            await repo.mark_outbox_dispatched(
                session, outbox_id=outbox_id, attempt_count=attempt_count
            )
            job = await repo.get_job_by_id(session, job_id)
            if job is None:
                return None
            if JobStatus(job.status) is JobStatus.DISPATCHING:
                await repo.create_event(
                    session,
                    job_id=job.id,
                    tenant_id=job.tenant_id,
                    event_type="job_dispatched",
                    message="Job dispatched for execution",
                    payload={
                        "dispatch_id": str(outbox_id),
                        "attempt": attempt_count,
                        "transport": self._dispatcher.name,
                    },
                )
            return job.tenant_id

    async def _mark_dispatch_failed(
        self, *, outbox_id: uuid.UUID, job_id: uuid.UUID, attempt_count: int
    ) -> uuid.UUID | None:
        async with self._session_factory() as session, session.begin():
            await repo.mark_outbox_failed(session, outbox_id=outbox_id, attempt_count=attempt_count)
            job = await repo.get_job_by_id(session, job_id)
            if job is None:
                return None
            if JobStatus(job.status) is not JobStatus.DISPATCHING:
                return job.tenant_id
            exhausted = attempt_count >= job.max_attempts
            target = JobStatus.FAILED if exhausted else JobStatus.DISPATCH_FAILED
            now = datetime.now(UTC)
            values: dict[str, Any] = {
                "error_code": "DISPATCH_FAILED",
                "error_summary": "Job dispatch failed; durable job preserved for recovery",
            }
            if exhausted:
                try:
                    assert_transition(job.status, target)
                except InvalidJobTransition:
                    target = JobStatus.DISPATCH_FAILED
                values["completed_at"] = now
            await repo.transition_job_status(
                session,
                job_id=job.id,
                expected_from=[JobStatus.DISPATCHING.value],
                target=target.value,
                values=values,
            )
            await repo.create_event(
                session,
                job_id=job.id,
                tenant_id=job.tenant_id,
                event_type="job_dispatch_failed",
                message="Job dispatch failed",
                payload={
                    "dispatch_id": str(outbox_id),
                    "attempt": attempt_count,
                    "status": target.value,
                },
            )
            return job.tenant_id

    async def execute_delivery(
        self, job_id: uuid.UUID, dispatch_id: uuid.UUID | None
    ) -> ExecutionOutcome:
        claimed: Job | None = None
        token: str | None = None
        outcome: ExecutionOutcome | None = None
        async with self._session_factory() as session, session.begin():
            claimed, token = await repo.claim_job_execution(
                session,
                job_id=job_id,
                lease_seconds=self._settings.job_lease_seconds,
            )
            if claimed is not None:
                thread_id = f"job:{claimed.id}"
                run = await repo.upsert_agent_run(
                    session,
                    tenant_id=claimed.tenant_id,
                    job_id=claimed.id,
                    thread_id=thread_id,
                    graph_version=GRAPH_VERSION,
                    status="running",
                )
                await repo.create_event(
                    session,
                    job_id=claimed.id,
                    tenant_id=claimed.tenant_id,
                    event_type="execution_started",
                    message="Job execution started",
                    payload={
                        "attempt_count": claimed.attempt_count,
                        "dispatch_id": str(dispatch_id) if dispatch_id else None,
                        "agent_run_id": str(run.id),
                    },
                )
            else:
                outcome = await self._classify_unclaimed(session, job_id, dispatch_id)
        if outcome is not None:
            return outcome
        if claimed is None or token is None:
            raise AppError(
                ErrorCode.INTERNAL_ERROR,
                "Claimed job or token is None",
                500,
            )
        return await self._execute_claimed_job(claimed, token)

    async def _classify_unclaimed(
        self, session: AsyncSession, job_id: uuid.UUID, dispatch_id: uuid.UUID | None
    ) -> ExecutionOutcome:
        current = await repo.get_job_by_id(session, job_id)
        if current is None:
            raise JobNotFoundError()
        status = JobStatus(current.status)
        if is_terminal(status):
            return ExecutionOutcome(job_id, status, "terminal_skipped")
        now = datetime.now(UTC)
        if status is JobStatus.RUNNING:
            expired = current.lease_expires_at is not None and current.lease_expires_at <= now
            if expired and current.attempt_count >= current.max_attempts:
                changed = await repo.fail_exhausted_expired_lease(
                    session,
                    job_id=job_id,
                    error_code="EXECUTION_LEASE_EXPIRED",
                    error_summary="Execution lease expired and retry attempts are exhausted",
                )
                if changed:
                    await repo.create_event(
                        session,
                        job_id=job_id,
                        tenant_id=current.tenant_id,
                        event_type="job_failed",
                        message="Execution lease expired with no attempts remaining",
                        payload={"dispatch_id": str(dispatch_id) if dispatch_id else None},
                    )
                    return ExecutionOutcome(job_id, JobStatus.FAILED, "failed")
            return ExecutionOutcome(job_id, status, "already_running")
        if current.attempt_count >= current.max_attempts:
            changed = await repo.fail_exhausted_claimable(
                session,
                job_id=job_id,
                error_code="EXECUTION_RETRIES_EXHAUSTED",
                error_summary="Job has no remaining execution attempts",
            )
            if changed:
                await repo.create_event(
                    session,
                    job_id=job_id,
                    tenant_id=current.tenant_id,
                    event_type="job_failed",
                    message="Execution attempts exhausted",
                )
                return ExecutionOutcome(job_id, JobStatus.FAILED, "failed")
        return ExecutionOutcome(job_id, status, "already_running")

    async def _execute_claimed_job(self, job: Job, token: str) -> ExecutionOutcome:
        lock_key = self._redis.keys.lock(job.tenant_id, job.id)
        lock_acquired = await self._redis.acquire_lock(
            lock_key, token=token, ttl_seconds=self._settings.job_lease_seconds
        )
        if not lock_acquired:
            self._logger.info(
                "redis_lock_not_acquired_db_fence_authoritative",
                job_id=str(job.id),
            )
        try:
            result_data, failure_code, failure_message = await self._run_graph(job, token)
            if failure_code is None and result_data is not None:
                return await self._persist_success(job, token, result_data)
            return await self._persist_failure(
                job,
                token,
                code=failure_code or "WORKFLOW_FAILED",
                message=failure_message or "Job workflow failed",
            )
        finally:
            if lock_acquired:
                await self._redis.release_lock(lock_key, token=token)

    async def _run_graph(
        self, job: Job, token: str
    ) -> tuple[dict[str, Any] | None, str | None, str | None]:
        thread_id = f"job:{job.id}"
        recorder: EventRecorder = DatabaseEventRecorder(
            session_factory=self._session_factory,
            job_id=job.id,
            tenant_id=job.tenant_id,
        )
        state = initial_state(
            job_id=str(job.id),
            tenant_id=str(job.tenant_id),
            user_id=str(job.user_id),
            thread_id=thread_id,
            task=job.task,
            max_iterations=min(self._settings.job_max_attempts, 3),
        )
        final_state: AgentState | None = None
        try:
            async with self._checkpointers.session() as checkpointer:
                graph = build_graph(
                    provider=self._provider,
                    resolve=self._resolve_agent_context,
                    usage=self._usage,
                    checkpointer=checkpointer,
                    recorder=recorder,
                )
                async with asyncio.timeout(self._settings.job_timeout_seconds):
                    raw_final = await graph.ainvoke(state, graph_config(thread_id))
                    final_state = cast(AgentState, raw_final)
        except TimeoutError:
            await recorder.record(
                event_type="job_timeout",
                message="Job execution exceeded its time budget",
            )
            return None, "EXECUTION_TIMEOUT", "Job execution exceeded the configured time budget"
        except Exception as exc:
            self._logger.warning(
                "job_workflow_error",
                job_id=str(job.id),
                error_type=type(exc).__name__,
            )
            await recorder.record(
                event_type="workflow_error",
                message="Job workflow execution failed",
                payload={"error_type": type(exc).__name__},
            )
            return None, "WORKFLOW_ERROR", "Job workflow execution failed"

        if final_state is None:
            return None, "WORKFLOW_ERROR", "Job workflow produced no state"
        evaluation = final_state.get("evaluation") or {}
        result = final_state.get("result")
        if (
            evaluation.get("status") == "completed"
            and isinstance(result, dict)
            and not final_state.get("errors")
        ):
            return result, None, None
        errors = final_state.get("errors") or []
        code = "WORKFLOW_FAILED"
        message = "Job workflow did not produce a valid result"
        if errors and isinstance(errors[-1], dict):
            code = str(errors[-1].get("code", code))
            message = str(errors[-1].get("message", message))
        return None, code, _short_error(message)

    async def _persist_success(
        self, job: Job, token: str, result: dict[str, Any]
    ) -> ExecutionOutcome:
        persisted = False
        async with self._session_factory() as session, session.begin():
            persisted = await repo.persist_completed_fenced(
                session, job_id=job.id, execution_token=token, result=result
            )
            if persisted:
                await repo.finish_agent_run(session, job_id=job.id, status="completed")
                await repo.create_event(
                    session,
                    job_id=job.id,
                    tenant_id=job.tenant_id,
                    event_type="job_completed",
                    message="Job completed successfully",
                    payload={
                        "attempt_count": job.attempt_count,
                        "provider": result.get("provider"),
                        "is_mock": result.get("is_mock"),
                    },
                )
        if not persisted:
            self._logger.warning("job_execution_ownership_lost", job_id=str(job.id))
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Job execution ownership was lost before completion",
                409,
            )
        await self._refresh_job_cache(tenant_id=job.tenant_id, job_id=job.id)
        return ExecutionOutcome(job.id, JobStatus.COMPLETED, "executed")

    async def _persist_failure(
        self, job: Job, token: str, *, code: str, message: str
    ) -> ExecutionOutcome:
        summary = _short_error(message)
        remaining = job.attempt_count < job.max_attempts and can_retry_job(code)
        persisted = False
        retry_outbox_id: uuid.UUID | None = None
        target_status = JobStatus.RETRYING if remaining else JobStatus.FAILED
        async with self._session_factory() as session, session.begin():
            if remaining:
                persisted = await repo.persist_retry_fenced(
                    session,
                    job_id=job.id,
                    execution_token=token,
                    error_code=code,
                    error_summary=summary,
                )
                if persisted:
                    outbox = await repo.create_outbox(
                        session, job_id=job.id, event_type="job.retry"
                    )
                    retry_outbox_id = outbox.id
                    await repo.finish_agent_run(
                        session, job_id=job.id, status="retrying", completed=False
                    )
                    await repo.create_event(
                        session,
                        job_id=job.id,
                        tenant_id=job.tenant_id,
                        event_type="job_retry_scheduled",
                        message="Job failed and a bounded retry was scheduled",
                        payload={
                            "attempt_count": job.attempt_count,
                            "max_attempts": job.max_attempts,
                            "error_code": code,
                        },
                    )
            else:
                persisted = await repo.persist_failed_fenced(
                    session,
                    job_id=job.id,
                    execution_token=token,
                    error_code=code,
                    error_summary=summary,
                )
                if persisted:
                    await repo.finish_agent_run(
                        session, job_id=job.id, status="failed", completed=True
                    )
                    await repo.create_event(
                        session,
                        job_id=job.id,
                        tenant_id=job.tenant_id,
                        event_type="job_failed",
                        message="Job failed after exhausting execution attempts",
                        payload={
                            "attempt_count": job.attempt_count,
                            "max_attempts": job.max_attempts,
                            "error_code": code,
                        },
                    )
        if not persisted:
            self._logger.warning("job_execution_ownership_lost", job_id=str(job.id))
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Job execution ownership was lost before recording failure",
                409,
            )
        await self._refresh_job_cache(tenant_id=job.tenant_id, job_id=job.id)
        if retry_outbox_id is not None:
            try:
                await self.dispatch_outbox(retry_outbox_id)
            except Exception as exc:
                self._logger.warning(
                    "job_retry_dispatch_error",
                    job_id=str(job.id),
                    error_type=type(exc).__name__,
                )
        return ExecutionOutcome(job.id, target_status, "retry_scheduled" if remaining else "failed")

    async def recover_dispatch(self, *, limit: int) -> RecoverCounts:
        now = datetime.now(UTC)
        lease_outbox_ids: list[uuid.UUID] = []
        leases_recovered = 0
        leases_failed = 0
        async with self._session_factory() as session, session.begin():
            expired_jobs = await repo.list_expired_lease_jobs(session, limit=limit, now=now)
            for job in expired_jobs:
                remaining = job.attempt_count < job.max_attempts
                changed = await repo.recover_expired_lease_job(
                    session,
                    job_id=job.id,
                    execution_token=job.execution_token,
                    attempts_remaining=remaining,
                    error_code=(
                        "LEASE_EXPIRED_RECOVERED" if remaining else "EXECUTION_LEASE_EXPIRED"
                    ),
                    error_summary=(
                        "Execution lease expired; job recovered for retry"
                        if remaining
                        else "Execution lease expired and attempts are exhausted"
                    ),
                )
                if not changed:
                    continue
                if remaining:
                    outbox = await repo.create_outbox(
                        session, job_id=job.id, event_type="job.retry"
                    )
                    lease_outbox_ids.append(outbox.id)
                    leases_recovered += 1
                    await repo.create_event(
                        session,
                        job_id=job.id,
                        tenant_id=job.tenant_id,
                        event_type="lease_recovered",
                        message="Expired execution lease recovered for bounded retry",
                        payload={
                            "attempt_count": job.attempt_count,
                            "max_attempts": job.max_attempts,
                        },
                    )
                else:
                    leases_failed += 1
                    await repo.create_event(
                        session,
                        job_id=job.id,
                        tenant_id=job.tenant_id,
                        event_type="job_failed",
                        message="Expired lease with no attempts remaining",
                    )

        outbox_recovered = 0
        outbox_failed = 0
        dispatch_ids: list[uuid.UUID] = list(dict.fromkeys(lease_outbox_ids))[:limit]
        remaining_slots = max(0, limit - len(dispatch_ids))
        if remaining_slots > 0:
            async with self._session_factory() as session:
                recoverable = await repo.list_recoverable_outbox(
                    session,
                    limit=remaining_slots,
                    max_attempts=self._settings.job_max_attempts,
                )
                for outbox in recoverable:
                    if outbox.id not in dispatch_ids:
                        dispatch_ids.append(outbox.id)
        for outbox_id in dispatch_ids[:limit]:
            result = await self.dispatch_outbox(outbox_id)
            if result == "dispatched":
                outbox_recovered += 1
            elif result == "failed":
                outbox_failed += 1
        return RecoverCounts(
            outbox_recovered=outbox_recovered,
            outbox_failed=outbox_failed,
            leases_recovered=leases_recovered,
            leases_failed=leases_failed,
        )

    async def get_job_detail(self, *, identity: Identity, job_id: uuid.UUID) -> JobDetail:
        async with self._session_factory() as session:
            job = await repo.get_job_for_tenant(
                session, tenant_id=identity.tenant_id, job_id=job_id
            )
            if job is None or not can_access_job(
                role=identity.role, user_id=identity.user_id, job_user_id=job.user_id
            ):
                raise JobNotFoundError()
            run = await repo.get_agent_run_by_job(session, job.id)
            return build_job_detail(job, run)

    async def list_jobs(
        self,
        *,
        identity: Identity,
        page: int,
        page_size: int,
        status: JobStatus | None,
    ) -> JobListData:
        user_filter = None if identity.role == "admin" else identity.user_id
        async with self._session_factory() as session:
            jobs, total = await repo.list_jobs(
                session,
                tenant_id=identity.tenant_id,
                user_id=user_filter,
                status=status,
                page=page,
                page_size=page_size,
            )
            runs = await repo.get_agent_runs_by_job_ids(session, [job.id for job in jobs])
            items = [build_job_detail(job, runs.get(job.id)) for job in jobs]
        return JobListData(
            items=items,
            page=page,
            page_size=page_size,
            total=total,
        )

    async def get_job_events(self, *, identity: Identity, job_id: uuid.UUID) -> JobEventsData:
        async with self._session_factory() as session:
            job = await repo.get_job_for_tenant(
                session, tenant_id=identity.tenant_id, job_id=job_id
            )
            if job is None or not can_access_job(
                role=identity.role, user_id=identity.user_id, job_user_id=job.user_id
            ):
                raise JobNotFoundError()
            events = await repo.list_job_events(
                session, tenant_id=identity.tenant_id, job_id=job_id
            )
            items = [
                JobEventItem(
                    event_id=event.id,
                    job_id=event.job_id,
                    event_type=event.event_type,
                    workflow_node=event.workflow_node,
                    message=event.message,
                    payload=event.payload,
                    created_at=event.created_at,
                )
                for event in events
            ]
        return JobEventsData(items=items)

    async def get_summary(self, *, identity: Identity) -> JobSummaryData:
        user_filter = None if identity.role == "admin" else identity.user_id
        async with self._session_factory() as session:
            counts = await repo.summary_jobs(
                session, tenant_id=identity.tenant_id, user_id=user_filter
            )
        by_status = {status.value: 0 for status in JobStatus}
        for key, value in counts.items():
            by_status[key] = value
        total = sum(by_status.values())
        completed = by_status.get(JobStatus.COMPLETED.value, 0)
        failed = by_status.get(JobStatus.FAILED.value, 0)
        cancelled = by_status.get(JobStatus.CANCELLED.value, 0)
        active = total - completed - failed - cancelled
        return JobSummaryData(
            total=total,
            by_status=by_status,
            active=active,
            completed=completed,
            failed=failed,
        )

    async def _refresh_job_cache(self, *, tenant_id: uuid.UUID, job_id: uuid.UUID) -> None:
        key = self._redis.keys.job(tenant_id, job_id)
        try:
            async with self._session_factory() as session:
                job = await repo.get_job_by_id(session, job_id)
            if job is None or job.tenant_id != tenant_id:
                await self._redis.delete(key)
                return
            snapshot = {
                "job_id": str(job.id),
                "status": job.status,
                "attempt_count": job.attempt_count,
                "max_attempts": job.max_attempts,
                "updated_at": job.updated_at.isoformat() if job.updated_at else None,
                "error_code": job.error_code,
            }
            await self._redis.set_json(
                key, snapshot, ttl_seconds=self._settings.job_cache_ttl_seconds
            )
        except Exception as exc:
            self._logger.warning(
                "job_cache_refresh_failed",
                job_id=str(job_id),
                error_type=type(exc).__name__,
            )
