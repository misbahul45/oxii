from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode, ForbiddenError
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ProviderError
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.cancel import Cancel, CancelInput
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.analytics.metrics import ComputeMetric
from oxii.modules.approvals.decision import ApproveDecision
from oxii.modules.copilot.answer import Answer
from oxii.modules.copilot.returns import AskReturns
from oxii.modules.execution.execute import Execute
from oxii.modules.execution.retry import Retry, RetryInput
from oxii.modules.knowledge.ingest import (
    MAX_INGEST_BYTES,
    SUPPORTED_MIME,
    IngestError,
    parse_document,
)
from oxii.modules.knowledge.library import list_active_documents, list_document_versions
from oxii.modules.knowledge.publish import Publish, read_source
from oxii.modules.knowledge.upload import UploadPublish
from oxii.modules.knowledge.withdraw import Archive, ArchiveInput
from oxii.modules.knowledge_graph.link import Link
from oxii.modules.knowledge_graph.resolve import Resolve
from oxii.modules.learning.draft import DraftHypothesis
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.learning.verdict import ReviewHypothesis, ReviewHypothesisInput
from oxii.modules.memory.confirm import Confirm, active_preferences
from oxii.modules.memory.revoke import Revoke, RevokeInput
from oxii.modules.notifications import ReadNotice, SetNoticePreferences, inbox
from oxii.modules.personalization.save import (
    ResetPreferences,
    ResetPreferencesInput,
    SavePreferences,
    current_preferences,
)
from oxii.modules.signals.acknowledge import Acknowledge, AcknowledgeInput
from oxii.modules.signals.review import ReviewSignal
from oxii.modules.workspace.operations import (
    Command,
    ConfigureWorkspace,
    Data,
    open_context,
    perform,
)

local_router = APIRouter(tags=["workspace"])
router = APIRouter(
    tags=["workspace"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)


class Response(BaseModel):
    data: Data
    request_id: str


class Operation:
    def __init__(
        self,
        request: Request,
        actor: Annotated[Identity, Depends(get_identity)],
        factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
        key: Annotated[str, Header(alias="Idempotency-Key")],
    ) -> None:
        self.actor = actor
        self.factory = factory
        self.key = key
        self.request_id = get_request_id(request.scope)
        self.embedding_provider = getattr(request.app.state, "embedding_provider", None)

    async def run(self, command: Command) -> Response:
        try:
            async with self.factory.begin() as db:
                result = await perform(
                    db,
                    self.actor,
                    command,
                    self.key,
                    correlation_id=self.request_id,
                    embedder=self.embedding_provider,
                )
        except ValueError as exc:
            raise AppError(ErrorCode.EXECUTION_CONFLICT, str(exc), 409) from exc
        except ProviderError as exc:
            raise AppError(ErrorCode.NOT_READY, "Answer provider unavailable", 503) from exc
        return Response(data=result, request_id=self.request_id)


OperationDep = Annotated[Operation, Depends(Operation)]


@router.get("/notifications")
async def list_notifications(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        data = await inbox(await open_context(db, actor, workspace_slug))
    return Response(data=data, request_id=get_request_id(request.scope))


@router.post("/notifications/requests")
async def mark_notification(body: ReadNotice, operation: OperationDep) -> Response:
    return await operation.run(body)


@router.post("/notifications/preferences")
async def save_notification_preferences(
    body: SetNoticePreferences, operation: OperationDep
) -> Response:
    return await operation.run(body)


@router.get("/knowledge/versions/{version_id}")
async def open_source(
    version_id: UUID,
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    try:
        async with factory.begin() as db:
            result = await read_source(db, actor, workspace_slug, version_id)
    except ValueError as exc:
        raise AppError(ErrorCode.EXECUTION_CONFLICT, "Source no longer available", 409) from exc
    return Response(data=result, request_id=get_request_id(request.scope))


@router.get("/knowledge/documents")
async def list_documents(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    q: str = Query(default="", max_length=200),
    limit: int = Query(default=50, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> Response:
    try:
        async with factory.begin() as db:
            ctx = await open_context(db, actor, workspace_slug)
            result = await list_active_documents(ctx, query=q, limit=limit, offset=offset)
    except ValueError as exc:
        raise AppError(ErrorCode.EXECUTION_CONFLICT, "Source no longer available", 409) from exc
    return Response(data=result, request_id=get_request_id(request.scope))


@router.get("/knowledge/documents/{document_id}/versions")
async def document_versions(
    document_id: UUID,
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    limit: int = Query(default=50, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        result = await list_document_versions(ctx, document_id, limit=limit, offset=offset)
    return Response(data=result, request_id=get_request_id(request.scope))


@router.post("/knowledge/uploads")
async def upload_knowledge(
    workspace_slug: Annotated[str, Form(min_length=1, max_length=100)],
    document_id: Annotated[UUID, Form()],
    subject: Annotated[str, Form(min_length=1, max_length=150)],
    version: Annotated[int, Form(ge=1)],
    file: Annotated[UploadFile, File()],
    op: OperationDep,
) -> Response:
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not name or len(name) > 255:
        raise AppError(ErrorCode.VALIDATION_ERROR, "A valid source filename is required", 422)
    data = await file.read(MAX_INGEST_BYTES + 1)
    await file.close()
    if len(data) > MAX_INGEST_BYTES:
        raise AppError(ErrorCode.PAYLOAD_TOO_LARGE, "Knowledge document is too large", 413)
    try:
        parsed = parse_document(
            data,
            source=str(document_id),
            version=str(version),
            declared_mime=file.content_type,
        )
    except IngestError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, str(exc), 422) from exc
    declared = file.content_type
    compatible = (
        not declared
        or declared == "application/octet-stream"
        or declared == parsed.mime
        or (declared == "text/plain" and parsed.mime in SUPPORTED_MIME)
        or {declared, parsed.mime} <= {"text/plain", "text/markdown"}
        or {declared, parsed.mime} <= {"text/xml", "application/xml"}
    )
    if not compatible:
        raise AppError(ErrorCode.VALIDATION_ERROR, "File content type does not match data", 422)
    content = "\n\n".join(chunk.text for chunk in parsed.chunks)
    if len(content) > MAX_INGEST_BYTES:
        raise AppError(ErrorCode.PAYLOAD_TOO_LARGE, "Extracted document is too large", 413)
    command = UploadPublish(
        workspace_slug=workspace_slug,
        document_id=document_id,
        subject=subject,
        version=version,
        content=content,
        source_name=name,
        source_mime=parsed.mime,
        declared_mime=declared,
        source_digest=parsed.digest,
        chunks=parsed.chunks,
    )
    return await op.run(command)


@router.post("/knowledge/requests")
async def publish(body: Publish, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/knowledge/documents/{document_id}/archive")
async def archive(document_id: UUID, body: ArchiveInput, op: OperationDep) -> Response:
    return await op.run(Archive.model_validate({**body.model_dump(), "document_id": document_id}))


@router.post("/copilot/requests")
async def ask_returns(body: AskReturns, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/copilot/answers")
async def answer(body: Answer, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/analytics/requests")
async def compute_metric(body: ComputeMetric, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/proactive-intelligence/requests")
async def review_signal(body: ReviewSignal, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge(alert_id: UUID, body: AcknowledgeInput, op: OperationDep) -> Response:
    return await op.run(Acknowledge.model_validate({**body.model_dump(), "alert_id": alert_id}))


@router.post("/automation-policy/requests")
async def set_policy(body: SetPolicy, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/action-center/requests")
async def propose(body: Propose, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/actions/{action_id}/cancel")
async def cancel(action_id: UUID, body: CancelInput, op: OperationDep) -> Response:
    return await op.run(Cancel.model_validate({**body.model_dump(), "action_id": action_id}))


@router.post("/approval/requests")
async def approve(body: ApproveDecision, op: OperationDep) -> Response:
    if op.actor.role == "USER":
        if body.reviewed_sha256 is None:
            raise ForbiddenError()
        return await op.run(body)
    if body.model_fields_set & {"reviewed_sha256", "decision", "reauth_token"}:
        return await op.run(body)
    return await op.run(Approve.model_validate(body.model_dump(exclude_unset=True)))


@router.post("/execution/requests")
async def execute(body: Execute, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/executions/{execution_id}/retry")
async def retry(execution_id: UUID, body: RetryInput, op: OperationDep) -> Response:
    return await op.run(Retry.model_validate({**body.model_dump(), "execution_id": execution_id}))


@router.post("/outcome/requests")
async def evaluate(body: Evaluate, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/learning/requests")
async def draft_hypothesis(body: DraftHypothesis, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/learning/hypotheses/{hypothesis_id}/review")
async def review_hypothesis(
    hypothesis_id: UUID, body: ReviewHypothesisInput, op: OperationDep
) -> Response:
    return await op.run(
        ReviewHypothesis.model_validate({**body.model_dump(), "hypothesis_id": hypothesis_id})
    )


@router.post("/knowledge-graph/requests")
async def link(body: Link, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/knowledge-graph/entities/resolve")
async def resolve(body: Resolve, op: OperationDep) -> Response:
    return await op.run(body)


@router.get("/memory")
async def list_preferences(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        try:
            records = await active_preferences(ctx)
        except ValueError as exc:
            raise AppError(ErrorCode.EXECUTION_CONFLICT, "Evidence unavailable", 409) from exc
    return Response(data={"items": records}, request_id=get_request_id(request.scope))


@router.post("/memory/requests")
async def confirm(body: Confirm, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/memory/{memory_id}/revoke")
async def revoke(memory_id: UUID, body: RevokeInput, op: OperationDep) -> Response:
    return await op.run(Revoke.model_validate({**body.model_dump(), "memory_id": memory_id}))


@router.get("/personalization")
async def get_personalization(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        record = await current_preferences(ctx)
    result = {**record, "workspace_slug": workspace_slug}
    return Response(data=result, request_id=get_request_id(request.scope))


@router.post("/personalization/requests")
async def save_personalization(body: SavePreferences, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/personalization/reset")
async def reset_personalization(body: ResetPreferencesInput, op: OperationDep) -> Response:
    return await op.run(ResetPreferences.model_validate(body.model_dump()))


@local_router.post("/workspace/settings", responses=router.responses)
async def configure_workspace(body: ConfigureWorkspace, op: OperationDep) -> Response:
    return await op.run(body)
