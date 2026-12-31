from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import ValidationError

from oxii.api.middleware import get_request_id
from oxii.core.background import BackgroundTaskRunner
from oxii.core.config import JobDispatchProvider, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.dependencies import get_identity
from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.infrastructure.llm.factory import create_reasoning_provider
from oxii.infrastructure.qstash.base import JobDispatcher
from oxii.infrastructure.qstash.dispatcher import QStashDispatcher
from oxii.infrastructure.qstash.receiver import verify_qstash_signature
from oxii.infrastructure.qstash.test_transport import TestDispatcher
from oxii.infrastructure.redis.service import create_redis_service
from oxii.modules.jobs.schemas import (
    InternalExecuteData,
    InternalExecuteRequest,
    InternalExecuteResponse,
    JobAcceptedData,
    JobAcceptedResponse,
    JobCreateRequest,
    JobDetailResponse,
    JobEventsResponse,
    JobListResponse,
    JobSummaryResponse,
    RecoverDispatchData,
    RecoverDispatchRequest,
    RecoverDispatchResponse,
)
from oxii.modules.jobs.service import JobService
from oxii.modules.jobs.types import JobStatus
from oxii.modules.orchestration.checkpoint import PostgresCheckpointerFactory

router = APIRouter(tags=["jobs"])
internal_router = APIRouter(tags=["internal"], include_in_schema=False)


async def get_job_service(request: Request) -> JobService:
    existing = getattr(request.app.state, "job_service", None)
    if isinstance(existing, JobService):
        return existing

    settings = get_settings()
    runner = BackgroundTaskRunner()
    redis = create_redis_service(settings)
    test_dispatcher: TestDispatcher | None = None
    dispatcher: JobDispatcher
    if settings.job_dispatch_provider is JobDispatchProvider.QSTASH:
        dispatcher = QStashDispatcher(settings=settings)
    else:
        test_dispatcher = TestDispatcher(settings=settings, runner=runner)
        dispatcher = test_dispatcher

    provider = create_reasoning_provider(settings)
    resolver_factory = getattr(request.app.state, "agent_context_factory", None)
    service = JobService(
        settings=settings,
        session_factory=create_session_factory(create_engine(settings)),
        redis=redis,
        dispatcher=dispatcher,
        provider=provider,
        resolve_agent_context=resolver_factory(provider) if resolver_factory else None,
        usage=getattr(request.app.state, "ai_usage_provider", None),
        checkpointer_factory=PostgresCheckpointerFactory(
            direct_database_url=settings.database_direct_url
        ),
    )
    if test_dispatcher is not None:

        async def execute_local(job_id: str, dispatch_id: str) -> None:
            await service.execute_delivery(UUID(job_id), UUID(dispatch_id))

        test_dispatcher.set_executor(execute_local)
    request.app.state.job_service = service
    request.app.state.job_runner = runner
    request.app.state.job_redis = redis
    return service


@router.post("", response_model=JobAcceptedResponse, status_code=202)
async def submit_job(
    body: JobCreateRequest,
    request: Request,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    identity: Identity = Depends(get_identity),
    service: JobService = Depends(get_job_service),
) -> JobAcceptedResponse:
    submission = await service.submit_job(
        identity=identity, task=body.task, idempotency_key=idempotency_key
    )
    return JobAcceptedResponse(
        data=JobAcceptedData(job_id=submission.job_id, status=submission.status),
        request_id=get_request_id(request.scope),
    )


@router.get("", response_model=JobListResponse)
async def list_jobs(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status: JobStatus | None = None,
    identity: Identity = Depends(get_identity),
    service: JobService = Depends(get_job_service),
) -> JobListResponse:
    data = await service.list_jobs(identity=identity, page=page, page_size=page_size, status=status)
    return JobListResponse(data=data, request_id=get_request_id(request.scope))


@router.get("/summary", response_model=JobSummaryResponse)
async def get_summary(
    request: Request,
    identity: Identity = Depends(get_identity),
    service: JobService = Depends(get_job_service),
) -> JobSummaryResponse:
    return JobSummaryResponse(
        data=await service.get_summary(identity=identity),
        request_id=get_request_id(request.scope),
    )


@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job(
    job_id: UUID,
    request: Request,
    identity: Identity = Depends(get_identity),
    service: JobService = Depends(get_job_service),
) -> JobDetailResponse:
    return JobDetailResponse(
        data=await service.get_job_detail(identity=identity, job_id=job_id),
        request_id=get_request_id(request.scope),
    )


@router.get("/{job_id}/events", response_model=JobEventsResponse)
async def get_job_events(
    job_id: UUID,
    request: Request,
    identity: Identity = Depends(get_identity),
    service: JobService = Depends(get_job_service),
) -> JobEventsResponse:
    return JobEventsResponse(
        data=await service.get_job_events(identity=identity, job_id=job_id),
        request_id=get_request_id(request.scope),
    )


async def verified_body(request: Request, path: str) -> bytes:
    body = await request.body()
    settings = get_settings()
    verify_qstash_signature(
        settings=settings,
        signature=request.headers.get("upstash-signature"),
        raw_body=body,
        url=f"{settings.api_base_url.rstrip('/')}{path}",
    )
    return body


@internal_router.post("/execute", response_model=InternalExecuteResponse)
async def internal_jobs_execute(
    request: Request,
    service: JobService = Depends(get_job_service),
) -> InternalExecuteResponse:
    body = await verified_body(request, "/internal/jobs/execute")
    try:
        delivery = InternalExecuteRequest.model_validate_json(body)
    except ValidationError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid delivery body", 422) from exc
    outcome = await service.execute_delivery(delivery.job_id, delivery.dispatch_id)
    return InternalExecuteResponse(
        data=InternalExecuteData(
            job_id=outcome.job_id, status=outcome.status, execution=outcome.execution
        ),
        request_id=get_request_id(request.scope),
    )


@internal_router.post("/recover-dispatch", response_model=RecoverDispatchResponse)
async def internal_jobs_recover_dispatch(
    request: Request,
    service: JobService = Depends(get_job_service),
) -> RecoverDispatchResponse:
    body = await verified_body(request, "/internal/jobs/recover-dispatch")
    try:
        recovery = RecoverDispatchRequest.model_validate_json(body)
    except ValidationError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid recovery body", 422) from exc
    counts = await service.recover_dispatch(limit=recovery.limit)
    return RecoverDispatchResponse(
        data=RecoverDispatchData(
            outbox_recovered=counts.outbox_recovered,
            outbox_failed=counts.outbox_failed,
            leases_recovered=counts.leases_recovered,
            leases_failed=counts.leases_failed,
        ),
        request_id=get_request_id(request.scope),
    )
