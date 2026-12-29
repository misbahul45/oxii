from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.infrastructure.llm.base import ProviderError
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.cancel import Cancel, CancelInput
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.analytics.metrics import ComputeMetric
from oxii.modules.copilot.answer import Answer
from oxii.modules.copilot.returns import AskReturns
from oxii.modules.execution.execute import Execute
from oxii.modules.execution.retry import Retry, RetryInput
from oxii.modules.knowledge.publish import Publish, read_source
from oxii.modules.knowledge.withdraw import Archive, ArchiveInput
from oxii.modules.knowledge_graph.link import Link
from oxii.modules.knowledge_graph.resolve import Resolve
from oxii.modules.learning.draft import DraftHypothesis
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.learning.verdict import ReviewHypothesis, ReviewHypothesisInput
from oxii.modules.memory.confirm import Confirm, active_preferences
from oxii.modules.memory.revoke import Revoke, RevokeInput
from oxii.modules.signals.acknowledge import Acknowledge, AcknowledgeInput
from oxii.modules.signals.review import ReviewSignal
from oxii.modules.workspace.operations import (
    Command,
    ConfigureWorkspace,
    Data,
    open_context,
    perform,
)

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

    async def run(self, command: Command) -> Response:
        try:
            async with self.factory.begin() as db:
                result = await perform(db, self.actor, command, self.key)
        except ValueError as exc:
            raise AppError(ErrorCode.EXECUTION_CONFLICT, str(exc), 409) from exc
        except ProviderError as exc:
            raise AppError(ErrorCode.NOT_READY, "Answer provider unavailable", 503) from exc
        return Response(data=result, request_id=self.request_id)


OperationDep = Annotated[Operation, Depends(Operation)]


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
async def approve(body: Approve, op: OperationDep) -> Response:
    return await op.run(body)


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


@router.post("/workspace/settings")
async def configure_workspace(body: ConfigureWorkspace, op: OperationDep) -> Response:
    return await op.run(body)
