import json
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import LLMProvider, get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.modules.knowledge.publish import Publish
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_stream_replay_history_and_isolation(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "llm_provider", LLMProvider.MOCK)
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            owner = await shop.actor("owner")
            await shop.run(
                "editor",
                Publish,
                document_id=uuid4(),
                subject="retur",
                version=1,
                content="14 hari",
            )
            factory = async_sessionmaker(
                await db.connection(),
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            app = create_app()
            app.dependency_overrides[get_session_factory] = lambda: factory
            app.dependency_overrides[get_identity] = lambda: owner
            path = "/api/v1/copilot/runs"
            headers = {"Idempotency-Key": str(uuid4())}
            body = {"conversation_id": str(uuid4()), "question": "Syarat retur?"}
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                first = await client.post(path, json=body, headers=headers)
                assert first.status_code == 200
                assert first.headers["content-type"].startswith("text/event-stream")
                events = [
                    json.loads(line[6:])
                    for line in first.text.splitlines()
                    if line.startswith("data: ")
                ]
                assert events[-1]["kind"] == "run.completed"
                assert events[-2]["payload"]["text"] == "14 hari"
                assert (await client.post(path, json=body, headers=headers)).text == first.text
                runs = (await client.get(path)).json()["data"]["runs"]
                assert len(runs) == 1
                assert runs[0]["events"] == events
                feedback = {
                    "run_id": runs[0]["id"],
                    "feedback": {
                        "rating": "down",
                        "reason": "Perhitungan salah",
                        "comment": "Cek sumber",
                    },
                }
                submitted = await client.patch(path, json=feedback)
                assert submitted.status_code == 200
                assert (await client.patch(path, json=feedback)).json() == submitted.json()
                stored = (await client.get(path)).json()["data"]["runs"][0]
                assert stored["feedback"] == feedback["feedback"]
                assert stored["events"] == events
                revision = await client.post(
                    path,
                    json={**body, "revision_of": runs[0]["id"]},
                    headers={"Idempotency-Key": str(uuid4())},
                )
                assert "run.completed" in revision.text
                latest = (await client.get(path)).json()["data"]["runs"][-1]
                assert latest["revision_of"] == runs[0]["id"]
                assert not latest.get("feedback")
                assert (
                    await client.patch(path, json={**feedback, "feedback": None})
                ).status_code == 200
                assert not (await client.get(path)).json()["data"]["runs"][0].get("feedback")
                multi = await client.post(
                    path,
                    json={
                        "conversation_id": str(uuid4()),
                        "question": "Bandingkan omzet dan harga",
                    },
                    headers={"Idempotency-Key": str(uuid4())},
                )
                branch = [
                    json.loads(line[6:])
                    for line in multi.text.splitlines()
                    if line.startswith("data: ")
                ]
                assert branch[-1]["kind"] == "run.completed"
                finished = [
                    event["payload"]["id"] for event in branch if event["kind"] == "tool.completed"
                ]
                assert sorted(finished) == ["catalog", "facts"]
                assert branch[-3]["payload"]["parent_ids"] == finished
                edit = {
                    "conversation_id": body["conversation_id"],
                    "title": "Panduan",
                    "archived": True,
                }
                assert (await client.patch(path, json=edit)).status_code == 200
                meta = (await client.get(path)).json()["data"]["metadata"]
                assert meta[body["conversation_id"]]["archived"]
                assert (await client.post(path, json=body, headers=headers)).status_code == 403
                other = await Shop(db).actor("owner")
                app.dependency_overrides[get_identity] = lambda: other
                assert (await client.get(path)).json()["data"]["runs"] == []
                assert (await client.patch(path, json=feedback)).status_code == 404
                assert (await client.patch(path, json=edit)).status_code == 403
    finally:
        await engine.dispose()
