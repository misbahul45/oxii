from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError, ErrorCode, ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.policy import ActivatePolicy
from oxii.modules.approvals.decision import ApproveDecision
from oxii.modules.approvals.reauth import Reauthenticate
from oxii.modules.approvals.revision import RequestRevision, RevisionInput
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import (
    Command,
    Data,
    open_context,
    perform,
)

router = APIRouter(
    tags=["decisions"],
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
                result = await perform(
                    db, self.actor, command, self.key, correlation_id=self.request_id
                )
        except ValueError as exc:
            raise AppError(ErrorCode.EXECUTION_CONFLICT, str(exc), 409) from exc
        return Response(data=result, request_id=self.request_id)


OperationDep = Annotated[Operation, Depends(Operation)]


class ActivatePolicyInput(BaseModel):
    workspace_slug: str
    expected_version: int


@router.post("/decisions/reauth")
async def reauthenticate(body: Reauthenticate, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/decisions/requests")
async def decide(body: ApproveDecision, op: OperationDep) -> Response:
    if op.actor.role == "USER" and body.reviewed_sha256 is None:
        raise ForbiddenError("Review the current proposal first")
    return await op.run(body)


@router.post("/workspace/approvals/{approval_id}/revision")
async def revise(approval_id: UUID, body: RevisionInput, op: OperationDep) -> Response:
    return await op.run(
        RequestRevision.model_validate({**body.model_dump(), "action_id": approval_id})
    )


@router.post("/workspace/automation/policies/{policy_id}/activate")
async def activate_policy(policy_id: UUID, body: ActivatePolicyInput, op: OperationDep) -> Response:
    return await op.run(
        ActivatePolicy.model_validate({**body.model_dump(), "policy_id": policy_id})
    )


@router.get("/decisions/proposals")
async def list_proposals(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        ctx.require("owner", "approver")
        rows = await db.execute(
            select(WorkspaceRecord.id, WorkspaceRecord.payload)
            .where(
                WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
                WorkspaceRecord.kind == "action_proposal",
            )
            .order_by(WorkspaceRecord.payload["created_at"].astext.desc(), WorkspaceRecord.id)
        )
        policy = await ctx.lookup("policy", actor.tenant_id)
        proposals = [
            {
                **payload,
                "id": str(record_id),
                "high_risk": policy is None or int(payload["amount"]) >= int(policy["threshold"]),
                "is_proposer": payload.get("proposer_id") == str(actor.user_id),
            }
            for record_id, payload in rows.all()
        ]
        decisions = await ctx.find("approval_decision")
    return Response(
        data={"items": proposals, "decisions": decisions},
        request_id=get_request_id(request.scope),
    )


@router.get("/automation/policies")
async def list_policies(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        ctx.require("owner")
        try:
            active = await ctx.get("policy", ctx.actor.tenant_id)
        except ValueError:
            active = None
        rows = await db.execute(
            select(WorkspaceRecord.id, WorkspaceRecord.payload)
            .where(
                WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
                WorkspaceRecord.kind == "policy_revision",
            )
            .order_by(WorkspaceRecord.id)
        )
        revisions = [{**payload, "id": str(record_id)} for record_id, payload in rows.all()]
    return Response(
        data={"active": active, "revisions": revisions},
        request_id=get_request_id(request.scope),
    )
