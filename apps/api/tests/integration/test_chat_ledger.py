from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError, NotFoundError
from oxii.modules.copilot import ledger
from oxii.modules.copilot.access import chat_context
from oxii.modules.workspace.operations import open_context
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_start_creates_run_with_started_event_and_replays_idempotently() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            actor = await shop.actor("owner")
            ctx = await chat_context(db, actor)
            run_id, conversation_id = uuid4(), uuid4()
            question = "Apa syarat retur?"
            run, created = await ledger.start(ctx, run_id, conversation_id, question)
            assert created is True
            assert run == {
                "id": str(run_id),
                "conversation_id": str(conversation_id),
                "owner_id": str(actor.user_id),
                "question": question,
                "created_at": ctx.now.isoformat(),
                "status": "running",
                "events": [
                    {
                        "version": 1,
                        "run_id": str(run_id),
                        "seq": 1,
                        "kind": "run.started",
                        "at": ctx.now.isoformat(),
                        "payload": {"conversation_id": str(conversation_id), "question": question},
                    }
                ],
            }
            replayed, again = await ledger.start(ctx, run_id, conversation_id, question)
            assert again is False
            assert replayed == run
            with pytest.raises(IdempotencyConflictError):
                await ledger.start(ctx, run_id, conversation_id, "Pertanyaan berbeda?")
            with pytest.raises(IdempotencyConflictError):
                await ledger.start(ctx, run_id, uuid4(), question)
            member_ctx = await open_context(db, await shop.actor("member"), shop.tenant.slug)
            with pytest.raises(ForbiddenError):
                await ledger.start(member_ctx, run_id, conversation_id, question)
            assert await ledger.read(ctx, run_id) == run
    finally:
        await engine.dispose()


async def test_append_sequences_events_until_a_terminal_kind_closes_the_run() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            actor = await shop.actor("owner")
            ctx = await chat_context(db, actor)
            run_id = uuid4()
            await ledger.start(ctx, run_id, uuid4(), "Halo")
            delta = await ledger.append(ctx, run_id, "assistant.text.delta", {"text": "Halo"})
            tool = await ledger.append(ctx, run_id, "tool.call", {"name": "search"})
            assert delta == {
                "version": 1,
                "run_id": str(run_id),
                "seq": 2,
                "kind": "assistant.text.delta",
                "at": ctx.now.isoformat(),
                "payload": {"text": "Halo"},
            }
            assert tool["seq"] == 3
            run = await ledger.read(ctx, run_id)
            assert [event["seq"] for event in run["events"]] == [1, 2, 3]
            assert [event["kind"] for event in run["events"]] == [
                "run.started",
                "assistant.text.delta",
                "tool.call",
            ]
            assert run["status"] == "running"
            closed = await ledger.append(ctx, run_id, "run.completed", {"ok": True})
            assert closed["seq"] == 4
            run = await ledger.read(ctx, run_id)
            assert run["status"] == "completed"
            assert run["events"][-1] == closed
            with pytest.raises(ValueError, match="terminal"):
                await ledger.append(ctx, run_id, "assistant.text.delta", {"text": " terlambat"})
            with pytest.raises(NotFoundError):
                await ledger.read(ctx, uuid4())
            with pytest.raises(NotFoundError):
                await ledger.append(ctx, uuid4(), "run.completed", {})
            member_ctx = await open_context(db, await shop.actor("member"), shop.tenant.slug)
            with pytest.raises(ForbiddenError):
                await ledger.read(member_ctx, run_id)
            with pytest.raises(ForbiddenError):
                await ledger.append(member_ctx, run_id, "run.failed", {})
    finally:
        await engine.dispose()


async def test_terminal_statuses_history_window_owner_scope_and_durability() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            actor = await shop.actor("owner")
            ctx = await chat_context(db, actor)
            base = datetime.now(UTC)
            failed_id, cancelled_id = uuid4(), uuid4()
            failed_ctx = replace(ctx, now=base - timedelta(seconds=2))
            cancelled_ctx = replace(ctx, now=base - timedelta(seconds=1))
            await ledger.start(failed_ctx, failed_id, uuid4(), "Gagal?")
            await ledger.append(failed_ctx, failed_id, "run.failed", {"reason": "timeout"})
            await ledger.start(cancelled_ctx, cancelled_id, uuid4(), "Batal?")
            await ledger.append(cancelled_ctx, cancelled_id, "run.cancelled", {})
            assert (await ledger.read(ctx, failed_id))["status"] == "failed"
            assert (await ledger.read(ctx, cancelled_id))["status"] == "cancelled"
            run_ids = []
            for index in range(60):
                run_id = uuid4()
                run_ids.append(run_id)
                moment = replace(ctx, now=base + timedelta(seconds=index))
                _, created = await ledger.start(moment, run_id, uuid4(), f"Pertanyaan {index}")
                assert created is True
            member_ctx = await open_context(db, await shop.actor("member"), shop.tenant.slug)
            member_run, _ = await ledger.start(member_ctx, uuid4(), uuid4(), "Milik member")
            history = await ledger.history(ctx)
            assert [item["id"] for item in history] == [str(value) for value in run_ids[10:]]
            assert [item["created_at"] for item in history] == sorted(
                item["created_at"] for item in history
            )
            assert [item["id"] for item in await ledger.history(member_ctx)] == [member_run["id"]]
            expected = await ledger.read(ctx, run_ids[0])
            await db.commit()
        async with AsyncSession(engine) as db2:
            ctx2 = await chat_context(db2, actor)
            assert await ledger.read(ctx2, run_ids[0]) == expected
            assert [item["id"] for item in await ledger.history(ctx2)] == [
                str(value) for value in run_ids[10:]
            ]
    finally:
        await engine.dispose()
