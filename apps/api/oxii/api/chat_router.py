import asyncio
from collections.abc import AsyncIterator
from contextlib import aclosing
from typing import Annotated
from uuid import UUID, uuid5

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import AppEnv, LLMProvider, get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.copilot.access import chat_context, require_processing
from oxii.modules.copilot.approval import accept, pending, with_receipts
from oxii.modules.copilot.contract import (
    ApprovalEdit,
    ChatRequest,
    ConversationEdit,
    FeedbackEdit,
    encode_event,
)
from oxii.modules.copilot.provider import POLICY_VERSION, stream_answer
from oxii.modules.copilot.response import local_answer, recheck
from oxii.modules.copilot.scenario import scenario
from oxii.modules.copilot.snapshot import business_snapshot, catalog_snapshot, resolve_followup
from oxii.modules.copilot.standard import discount_advice
from oxii.modules.copilot.workflow import analyze
from oxii.modules.memory.confirm import active_preferences, presentation_hints
from oxii.modules.workspace.operations import Data

router = APIRouter(prefix="/copilot", tags=["copilot"])
Actor = Annotated[Identity, Depends(get_identity)]
Factory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]


@router.get("/runs")
async def list_chat_runs(actor: Actor, factory: Factory) -> Data:
    from oxii.modules.copilot.ledger import history

    async with factory.begin() as db:
        ctx = await chat_context(db, actor)
        records = await ctx.find("chat_metadata", owner_id=str(actor.user_id))
        metadata = {record["conversation_id"]: record for record in records}
        runs = [await with_receipts(ctx, run) for run in await history(ctx)]
        return {"data": {"runs": runs, "metadata": metadata}}


@router.patch("/runs")
async def edit_conversation(
    body: ConversationEdit | FeedbackEdit | ApprovalEdit, actor: Actor, factory: Factory
) -> Data:
    from oxii.modules.copilot.ledger import history

    async with factory.begin() as db:
        ctx = await chat_context(db, actor)
        if isinstance(body, ApprovalEdit):
            if get_settings().app_env not in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
                raise ForbiddenError()
            try:
                decision = await accept(ctx, body.run_id, body.approve_action)
            except ValueError as exc:
                raise ForbiddenError("Usulan tidak lagi berlaku.") from exc
            return {"data": decision}
        if isinstance(body, FeedbackEdit):
            from oxii.modules.copilot.ledger import rate

            return {
                "data": await rate(
                    ctx, body.run_id, body.feedback.model_dump() if body.feedback else None
                )
            }
        key = uuid5(actor.user_id, str(body.conversation_id))
        if not any(
            item["conversation_id"] == str(body.conversation_id) for item in await history(ctx)
        ):
            raise ForbiddenError()
        row = {**body.model_dump(mode="json"), "owner_id": str(actor.user_id)}
        await ctx.put("chat_metadata", key, row)
        return {"data": row}


@router.post("/runs", response_class=StreamingResponse)
async def respond(
    body: ChatRequest,
    request: Request,
    actor: Actor,
    factory: Factory,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
) -> StreamingResponse:
    from oxii.modules.copilot.ledger import append, history, start

    settings = get_settings()
    local = settings.llm_provider == LLMProvider.MOCK
    if local and settings.app_env not in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
        raise ForbiddenError()
    async with factory.begin() as db:
        ctx = await chat_context(db, actor)
        await require_processing(ctx)
        meta = await ctx.lookup("chat_metadata", uuid5(actor.user_id, str(body.conversation_id)))
        if meta and meta["archived"]:
            raise ForbiddenError()
        prior = [
            run
            for run in await history(ctx)
            if run["conversation_id"] == str(body.conversation_id) and run["status"] == "completed"
        ]
        run, created = await start(ctx, key, body.conversation_id, body.question, body.revision_of)
        if body.revision_of:
            from oxii.modules.copilot.ledger import read

            prior = [await read(ctx, body.revision_of)]
    previous = prior[-1] if prior else {}
    subject = next(
        (
            event["payload"].get("subject", "")
            for event in previous.get("events", [])
            if event["kind"] == "tool.completed" and event["payload"].get("id") == "facts"
        ),
        "",
    )

    resolved = resolve_followup(body.question, previous)
    transaction = asyncio.Lock()

    async def emit(kind: str, payload: Data) -> str:
        async with transaction, factory.begin() as session:
            active = await chat_context(session, actor)
            if not kind.startswith("run."):
                await require_processing(active)
            event = await append(active, key, kind, payload)
        return encode_event(event)

    async def generate() -> AsyncIterator[str]:
        try:
            for event in run["events"]:
                yield encode_event(event)
            if not created:
                return
            async with asyncio.timeout(75):
                if body.question.casefold().strip(".?! ") == "tampilkan usulan harga":
                    if settings.app_env not in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
                        raise ForbiddenError()
                    async with factory.begin() as session:
                        active = await chat_context(session, actor)
                        cards = await pending(active)
                    yield await emit("approval.requested", {"items": cards})
                    yield await emit("assistant.message.started", {"mode": "policy"})
                    yield await emit(
                        "assistant.text.delta",
                        {
                            "text": "Tinjau usulan. Persetujuan belum mengubah harga."
                            if cards
                            else "Tidak ada usulan harga yang dapat ditinjau."
                        },
                    )
                    yield await emit("run.completed", {})
                    return

                async def read(source: str) -> Data:
                    async with transaction, factory.begin() as session:
                        active = await chat_context(session, actor)
                        await require_processing(active)
                        if source == "catalog":
                            return await catalog_snapshot(active)
                        return await business_snapshot(
                            active,
                            resolved,
                            subject,
                            embedder=getattr(request.app.state, "embedding_provider", None),
                        )

                snapshot: Data = {}
                if body.revision_of:
                    snapshot["revision_reason"] = (previous.get("feedback") or {}).get("reason", "")
                sources: list[str] = []
                async for kind, payload in analyze(resolved, read):
                    if kind == "tool.completed":
                        sources.append(payload["id"])
                        snapshot.update({k: v for k, v in payload.items() if k != "id"})
                    yield await emit(kind, payload)
                if body.revision_of:
                    snapshot["recheck"] = recheck(previous, snapshot)
                    yield await emit("revision.checked", snapshot["recheck"])
                advice = None
                if "diskon" in body.question.casefold() and "%" in body.question:
                    async with factory.begin() as session:
                        active = await chat_context(session, actor)
                        await require_processing(active)
                        preferences = await active_preferences(active)
                    advice = discount_advice(body.question, [p["preference"] for p in preferences])
                if advice:
                    yield await emit("standard.checked", advice)
                    yield await emit(
                        "assistant.message.started", {"mode": "policy", "parent_ids": sources}
                    )
                    yield await emit("assistant.text.delta", {"text": advice["message"]})
                    yield await emit("run.completed", {})
                    return
                if "simulasi" in body.question.casefold():
                    yield await emit(
                        "tool.started", {"id": "scenario", "label": "Periksa prasyarat simulasi"}
                    )
                    comparison = await scenario(
                        body.question,
                        snapshot,
                        actor.tenant_id,
                        actor.user_id,
                        key,
                        getattr(request.app.state, "price_sandbox", None),
                    )
                    yield await emit("tool.completed", {"id": "scenario", **comparison})
                    yield await emit(
                        "assistant.message.started", {"mode": "policy", "parent_ids": ["scenario"]}
                    )
                    yield await emit(
                        "assistant.text.delta",
                        {
                            "text": comparison.get(
                                "message",
                                "Perbandingan tersedia di kanvas. Harga aktif tidak berubah.",
                            )
                        },
                    )
                    yield await emit("run.completed", {})
                    return
                yield await emit(
                    "assistant.message.started",
                    {
                        "mode": "local" if local else "model",
                        "parent_ids": sources,
                        "policy_version": POLICY_VERSION,
                        "model": settings.llm_model,
                    },
                )
                if local:
                    yield await emit("assistant.text.delta", {"text": local_answer(snapshot)})
                else:
                    async with factory.begin() as session:
                        active = await chat_context(session, actor)
                        await require_processing(active)
                        snapshot["presentation"] = await presentation_hints(active)
                    stream = stream_answer(
                        request, actor, key, body.question, snapshot, previous.get("question", "")
                    )
                    length = 0
                    async with aclosing(stream) as tokens:
                        async for token in tokens:
                            if not token:
                                continue
                            length += len(token)
                            if length > 16000:
                                raise ValueError("Answer too long")
                            yield await emit("assistant.text.delta", {"text": token})
                    if not length:
                        raise ValueError("Empty response")
            yield await emit("run.completed", {})
        except (asyncio.CancelledError, GeneratorExit):
            if created:
                await asyncio.shield(emit("run.cancelled", {}))
            raise
        except Exception:
            if not created:
                raise
            yield await emit("run.failed", {"message": "Jawaban terhenti. Silakan coba lagi."})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )
