"""Jobs API router for the OXII backend.

Handles job submission, status, details, events, and summary endpoints.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request

from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode, JobNotFoundError, RateLimitedError
from oxii.core.logging import get_logger
from oxii.core.security import Identity
from oxii.infrastructure.llm.factory import create_reasoning_provider
from oxii.infrastructure.qstash.dispatcher import QStashDispatcher
from oxii.infrastructure.redis.service import create_redis_service
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.jobs.repository import (
    create_event,
    create_job,
    get_agent_runs_by_job_ids,
    get_job_by_idempotency_key,
    get_job_for_tenant,
    list_job_events,
    list_jobs,
    summary_jobs,
)
from oxii.modules.jobs.schemas import (
    InternalExecuteData,
    InternalExecuteResponse,
    JobAcceptedData,
    JobAcceptedResponse,
    JobCreateRequest,
    JobDetailResponse,
    JobEventItem,
    JobEventsData,
    JobEventsResponse,
    JobListResponse,
    JobStatus,
    JobSummaryData,
    JobSummaryResponse,
    RecoverDispatchData,
    RecoverDispatchResponse,
)
from oxii.modules.orchestration.checkpoint import PostgresCheckpointerFactory

if TYPE_CHECKING:
    from oxii.modules.jobs.service import JobService

router = APIRouter(tags=["jobs"])
logger = get_logger("oxii.jobs_api")

# Singleton services - initialized on first request
_job_service: ... = None  # type: ignore


def dispatch_outbox(outbox_id: uuid.UUID, job_id: uuid.UUID) -> None:
    """Dispatch an outbox record via QStash.

    This is a standalone helper used by the router when a full JobService
    instance is not available inline. It creates a minimal dispatcher
    and publishes the job dispatch callback.
    """
    from oxii.core.config import get_settings
    from oxii.infrastructure.qstash.dispatcher import QStashDispatcher

    settings = get_settings()
    if settings.job_dispatch_provider != "qstash":
        return
    dispatcher = QStashDispatcher(settings=settings)
    asyncio.run(
        dispatcher.publish(job_id=str(job_id), dispatch_id=str(outbox_id))
    )


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from oxii.modules.jobs.service import JobService


def _get_job_service(
    session_factory,
    redis,
    dispatcher,
    provider,
    checkpointer_factory,
) -> JobService:
    from oxii.modules.jobs.service import JobService

    return JobService(
        settings=get_settings(),
        session_factory=session_factory,
        redis=redis,
        dispatcher=dispatcher,
        provider=provider,
        checkpointer_factory=checkpointer_factory,
    )


@router.post(
    "/",
    response_model=JobAcceptedResponse,
    status_code=202,
    summary="Submit a new job for execution",
)
async def submit_job(
    *,
    request: Request,
    identity: Identity = Depends(get_identity),
    task: str,
    idempotency_key: str,
    job_type: str = "agent_run",
) -> JobAcceptedResponse:
    """Submit a new job for execution.

    - **task**: The job task description
    - **idempotency-key**: Key to prevent duplicate submissions
    - **job-type**: Type of job (defaults to "agent_run")
    """
    settings = get_settings()

    # Get session factory and initialize dependencies
    session_factory = await get_session_factory()

    redis_service = create_redis_service(settings)

    if settings.job_dispatch_provider == "qstash":
        dispatcher = QStashDispatcher(settings=settings)
    else:
        dispatcher = None

    provider = create_reasoning_provider(settings)

    if settings.app_env != "production":
        checkpointer_factory = PostgresCheckpointerFactory(
            direct_database_url=settings.database_direct_url
        )
    else:
        checkpointer_factory = None

    session = await session_factory()
    job_service = _get_job_service(
        session_factory, redis_service, dispatcher, provider, checkpointer_factory
    )

    # Submit the job

    create_req = JobCreateRequest(task=task)
    normalized_task = create_req.task.strip()
    if not normalized_task:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Task must not be empty", 422)
    if len(normalized_task) > settings.job_max_task_chars:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            f"Task exceeds maximum length of {settings.job_max_task_chars} characters",
            422,
        )

    key = idempotency_key.strip() if idempotency_key else str(uuid4())
    if not key or len(key) > 200:
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            "Idempotency-Key must be a non-empty value of at most 200 characters",
            422,
        )

    # Rate limiting
    rate_key = redis_service.keys.rate(identity.tenant_id, identity.user_id)
    count = await redis_service.increment(rate_key, ttl_seconds=60)
    if count is not None and count > settings.job_rate_limit_per_minute:
        raise RateLimitedError()

    # Check idempotency key
    existing = await get_job_by_idempotency_key(
        session, tenant_id=identity.tenant_id, idempotency_key=key
    )
    if existing is not None:
        if existing.task != normalized_task:
            raise AppError(
                ErrorCode.IDEMPOTENCY_CONFLICT,
                "Idempotency-Key was already used with a different task",
                409,
            )
        # Return existing job
        return JobAcceptedResponse(
            data=JobAcceptedData(
                job_id=existing.id,
                status=JobStatus(existing.status),
            ),
            request_id=request.headers.get("x-request-id", ""),
        )

    # Create job in transaction
    try:
        async with session.begin():
            job = await create_job(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                task=normalized_task,
                job_type=job_type,
                idempotency_key=key,
                max_attempts=settings.job_max_attempts,
            )

            # Create outbox record
            from oxii.modules.jobs.repository import create_outbox

            outbox = await create_outbox(session, job_id=job.id)

            # Create event
            await create_event(
                session,
                job_id=job.id,
                tenant_id=identity.tenant_id,
                event_type="job_created",
                message="Job accepted and queued",
                payload={"job_type": job_type, "status": JobStatus.QUEUED.value},
            )

            # Audit log
            await create_audit_log(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                action="job.created",
                resource_type="job",
                resource_id=str(job.id),
                details={"job_type": job_type},
            )

            # Refresh Redis cache
            await redis_service._refresh_job_cache(
                tenant_id=identity.tenant_id, job_id=job.id
            )

    except Exception:
        await session.rollback()
        raise

    # Dispatch via QStash
    try:
        await dispatch_outbox(outbox.id, job.id)
    except Exception as exc:
        logger.warning(
            "job_dispatch_unexpected_error",
            job_id=str(job.id),
            error_type=type(exc).__name__,
        )

    return JobAcceptedResponse(
        data=JobAcceptedData(job_id=job.id, status=JobStatus(job.status)),
        request_id=request.headers.get("x-request-id", ""),
    )


@router.get(
    "/",
    response_model=JobListResponse,
    summary="List jobs with pagination and optional status filter",
)
async def list_jobs_endpoint(
    *,
    identity: Identity = Depends(get_identity),
    page: int = 1,
    page_size: int = 50,
    status: JobStatus | None = None,
    request: Request,
) -> JobListResponse:
    """List jobs for the authenticated user/tenant.

    - **page**: Page number (1-indexed)
    - **page_size**: Items per page
    - **status**: Filter by job status
    """
    session_factory = await get_session_factory()
    session = await session_factory()

    user_filter = None if identity.role == "admin" else identity.user_id

    jobs, total = await list_jobs(
        session,
        tenant_id=identity.tenant_id,
        user_id=user_filter,
        status=status,
        page=page,
        page_size=page_size,
    )

    # Build job detail objects

    runs = await get_agent_runs_by_job_ids(session, [job.id for job in jobs])

    items = []
    for job in jobs:
        run = runs.get(job.id)
        from oxii.modules.jobs.service import build_job_detail

        items.append(build_job_detail(job, run))

    return JobListResponse(
        data=items,
        request_id=request.headers.get("x-request-id", ""),
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
    summary="Get job details by ID",
)
async def get_job_detail(
    *,
    identity: Identity = Depends(get_identity),
    job_id: UUID,
    request: Request,
) -> JobDetailResponse:
    """Get job details by ID.

    - **job_id**: The job UUID
    """
    session_factory = await get_session_factory()
    session = await session_factory()

    job = await get_job_for_tenant(session, tenant_id=identity.tenant_id, job_id=job_id)
    if job is None:
        raise JobNotFoundError()

    # Check access
    from oxii.modules.jobs.policies import can_access_job

    if not can_access_job(
        role=identity.role, user_id=identity.user_id, job_user_id=job.user_id
    ):
        raise JobNotFoundError()

    from oxii.modules.orchestration.repository import get_agent_run_by_job

    run = await get_agent_run_by_job(session, job.id)

    from oxii.modules.jobs.service import build_job_detail

    detail = build_job_detail(job, run)

    return JobDetailResponse(
        data=detail,
        request_id=request.headers.get("x-request-id", ""),
    )


@router.get(
    "/{job_id}/events",
    response_model=JobEventsResponse,
    summary="Get job execution events",
)
async def get_job_events(
    *,
    identity: Identity = Depends(get_identity),
    job_id: UUID,
    request: Request,
) -> JobEventsResponse:
    """Get job execution events.

    - **job_id**: The job UUID
    """
    session_factory = await get_session_factory()
    session = await session_factory()

    job = await get_job_for_tenant(session, tenant_id=identity.tenant_id, job_id=job_id)
    if job is None:
        raise JobNotFoundError()

    from oxii.modules.jobs.policies import can_access_job

    if not can_access_job(
        role=identity.role, user_id=identity.user_id, job_user_id=job.user_id
    ):
        raise JobNotFoundError()

    events = await list_job_events(
        session, tenant_id=identity.tenant_id, job_id=job.id
    )

    items = [
        JobEventsData(
            items=[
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
        )
    ]

    return JobEventsResponse(
        data=items[0] if items else JobEventsData(items=[]),
        request_id=request.headers.get("x-request-id", ""),
    )


@router.get(
    "/summary",
    response_model=JobSummaryResponse,
    summary="Get job summary counts",
)
async def get_job_summary(
    *,
    identity: Identity = Depends(get_identity),
    request: Request,
) -> JobSummaryResponse:
    """Get job summary counts for the authenticated user/tenant.

    Returns counts by status including total, active, completed, and failed.
    """
    session_factory = await get_session_factory()
    session = await session_factory()

    counts = await summary_jobs(session, tenant_id=identity.tenant_id, user_id=None)

    from oxii.modules.jobs.types import JobStatus

    by_status = {status.value: 0 for status in JobStatus}
    for key, value in counts.items():
        by_status[key] = value

    total = sum(by_status.values())
    completed = by_status.get(JobStatus.COMPLETED.value, 0)
    failed = by_status.get(JobStatus.FAILED.value, 0)

    # Count cancelled if present
    if hasattr(JobStatus, "CANCELLED"):
        cancelled = by_status.get(JobStatus.CANCELLED.value, 0)
    else:
        cancelled = 0
    active = total - completed - failed - cancelled

    summary = JobSummaryData(
        total=total,
        by_status=by_status,
        active=active,
        completed=completed,
        failed=failed,
    )

    return JobSummaryResponse(
        data=summary,
        request_id=request.headers.get("x-request-id", ""),
    )


# Internal endpoints

@router.post(
    "/internal/execute",
    response_model=InternalExecuteResponse,
    summary="Execute a job delivery (QStash callback)",
    include_in_schema=False,
)
async def internal_jobs_execute(
    *,
    request: Request,
    job_id: UUID,
    dispatch_id: UUID,
    raw_body: bytes,
) -> InternalExecuteResponse:
    """Execute a job delivery from QStash signature-verified callback.

    This endpoint is called by QStash after verifying the signature.
    Only necessary execution identifiers travel through QStash;
    job data is loaded from PostgreSQL after verification.
    """
    from oxii.core.config import get_settings as get_current_settings
    from oxii.infrastructure.qstash.receiver import verify_qstash_signature

    settings = get_current_settings()

    signature = request.headers.get("upstash-signature", "")
    try:
        verify_qstash_signature(
            settings=settings,
            signature=signature,
            raw_body=raw_body,
            url=str(request.url).rstrip("/internal/execute"),
        )
    except Exception as exc:
        raise AppError(ErrorCode.INVALID_SIGNATURE, "Invalid QStash signature", 401) from exc

    session_factory = await get_session_factory()
    redis_service = create_redis_service(settings)

    async with session_factory() as session:
        from oxii.modules.jobs.service import JobService

        if settings.job_dispatch_provider == "qstash":
            dispatcher = QStashDispatcher(settings=settings)
        else:
            dispatcher = None

        provider = create_reasoning_provider(settings)

        if settings.app_env != "production":
            checkpointer_factory = PostgresCheckpointerFactory(
                direct_database_url=settings.database_direct_url
            )
        else:
            checkpointer_factory = None

        job_service = JobService(
            settings=settings,
            session_factory=lambda: session,
            redis=redis_service,
            dispatcher=dispatcher,
            provider=provider,
            checkpointer_factory=checkpointer_factory,
        )

        outcome = await job_service.execute_delivery(
            job_id=str(job_id), dispatch_id=str(dispatch_id)
        )

    return InternalExecuteResponse(
        data=InternalExecuteData(
            job_id=outcome.job_id,
            status=outcome.status,
            execution=outcome.execution,
        ),
        request_id=request.headers.get("x-request-id", ""),
    )


@router.post(
    "/internal/recover-dispatch",
    response_model=RecoverDispatchResponse,
    summary="Recover expired leases and dispatch pending jobs",
    include_in_schema=False,
)
async def internal_jobs_recover_dispatch(
    *,
    request: Request,
    limit: int = 20,
) -> RecoverDispatchResponse:
    """Recover expired leases and dispatch pending jobs.

    - **limit**: Maximum number of outbox records to recover
    """
    settings = get_settings()

    session_factory = await get_session_factory()
    async with session_factory() as session:
        from oxii.modules.jobs.service import JobService

        if settings.job_dispatch_provider == "qstash":
            dispatcher = QStashDispatcher(settings=settings)
        else:
            dispatcher = None

        provider = create_reasoning_provider(settings)

        if settings.app_env != "production":
            checkpointer_factory = PostgresCheckpointerFactory(
                direct_database_url=settings.database_direct_url
            )
        else:
            checkpointer_factory = None

        job_service = JobService(
            settings=settings,
            session_factory=lambda: session,
            redis=create_redis_service(settings),
            dispatcher=dispatcher,
            provider=provider,
            checkpointer_factory=checkpointer_factory,
        )

        counts = await job_service.recover_dispatch(limit=limit)

    return RecoverDispatchResponse(
        data=RecoverDispatchData(
            outbox_recovered=counts.outbox_recovered,
            outbox_failed=counts.outbox_failed,
            leases_recovered=counts.leases_recovered,
            leases_failed=counts.leases_failed,
        ),
        request_id=request.headers.get("x-request-id", ""),
    )