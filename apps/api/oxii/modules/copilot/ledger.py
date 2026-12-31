from uuid import UUID

from sqlalchemy import select

from oxii.core.errors import ForbiddenError, IdempotencyConflictError, NotFoundError
from oxii.modules.copilot.evaluation import evaluate_feedback
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data

RUN_KIND = "chat_run"
EVENT_VERSION = 1
STARTED_KIND = "run.started"
RUNNING_STATUS = "running"
TERMINAL_STATUS = {
    "run.completed": "completed",
    "run.failed": "failed",
    "run.cancelled": "cancelled",
}
HISTORY_LIMIT = 50


def _event(ctx: Context, run_id: UUID, seq: int, kind: str, payload: Data) -> Data:
    return {
        "version": EVENT_VERSION,
        "run_id": str(run_id),
        "seq": seq,
        "kind": kind,
        "at": ctx.now.isoformat(),
        "payload": payload,
    }


def _new_run(ctx: Context, run_id: UUID, conversation_id: UUID, question: str) -> Data:
    return {
        "id": str(run_id),
        "conversation_id": str(conversation_id),
        "owner_id": str(ctx.actor.user_id),
        "question": question,
        "created_at": ctx.now.isoformat(),
        "status": RUNNING_STATUS,
        "events": [
            _event(
                ctx,
                run_id,
                1,
                STARTED_KIND,
                {"conversation_id": str(conversation_id), "question": question},
            )
        ],
    }


async def _owned_run(ctx: Context, run_id: UUID) -> Data:
    run = await ctx.lookup(RUN_KIND, run_id)
    if run is None:
        raise NotFoundError()
    if run["owner_id"] != str(ctx.actor.user_id):
        raise ForbiddenError()
    return run


async def start(
    ctx: Context,
    run_id: UUID,
    conversation_id: UUID,
    question: str,
    revision_of: UUID | None = None,
) -> tuple[Data, bool]:
    existing = await ctx.lookup(RUN_KIND, run_id)
    if existing is not None:
        if existing["owner_id"] != str(ctx.actor.user_id):
            raise ForbiddenError()
        if existing["conversation_id"] != str(conversation_id) or existing["question"] != question:
            raise IdempotencyConflictError()
        if existing.get("revision_of") != (str(revision_of) if revision_of else None):
            raise IdempotencyConflictError()
        return existing, False
    run = _new_run(ctx, run_id, conversation_id, question)
    if revision_of:
        prior = await _owned_run(ctx, revision_of)
        if (
            prior["conversation_id"] != str(conversation_id)
            or prior["question"] != question
            or prior["status"] != "completed"
        ):
            raise ForbiddenError()
        run["revision_of"] = str(revision_of)
    await ctx.put(RUN_KIND, run_id, run)
    return run, True


async def append(ctx: Context, run_id: UUID, kind: str, payload: Data) -> Data:
    run = await _owned_run(ctx, run_id)
    if run["status"] != RUNNING_STATUS:
        raise ValueError("Run already terminal")
    event = _event(ctx, run_id, len(run["events"]) + 1, kind, payload)
    run["events"].append(event)
    terminal = TERMINAL_STATUS.get(kind)
    if terminal is not None:
        run["status"] = terminal
    await ctx.put(RUN_KIND, run_id, run)
    return event


async def read(ctx: Context, run_id: UUID) -> Data:
    return await _owned_run(ctx, run_id)


async def history(ctx: Context) -> list[Data]:
    statement = (
        select(WorkspaceRecord.payload)
        .where(
            WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
            WorkspaceRecord.kind == RUN_KIND,
            WorkspaceRecord.payload["owner_id"].astext == str(ctx.actor.user_id),
        )
        .order_by(WorkspaceRecord.payload["created_at"].astext.desc(), WorkspaceRecord.id.desc())
        .limit(HISTORY_LIMIT)
    )
    return list(reversed((await ctx.db.scalars(statement)).all()))


async def rate(ctx: Context, run_id: UUID, value: Data | None) -> Data:
    run = await _owned_run(ctx, run_id)
    if run["status"] != "completed" or not any(
        e["kind"] == "assistant.text.delta" for e in run["events"]
    ):
        raise ForbiddenError()
    if run.get("feedback") != value:
        run["feedback"] = value
        run["feedback_evaluation"] = evaluate_feedback(run, value)
        run["feedback_updated_at"] = ctx.now.isoformat()
        run["feedback_revoked_at"] = None if value else ctx.now.isoformat()
        await ctx.put(RUN_KIND, run_id, run)
    return {"run_id": str(run_id), "feedback": value}
