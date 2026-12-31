import asyncio

from oxii.modules.copilot.workflow import analyze


async def test_specialists_read_independent_sources_and_join_once() -> None:
    started = set()
    both = asyncio.Event()

    async def read(source):
        started.add(source)
        if len(started) == 2:
            both.set()
        await asyncio.wait_for(both.wait(), 2)
        return {"revenue": 5000} if source == "facts" else {"prices": []}

    events = [event async for event in analyze("Bandingkan omzet dan harga", read)]
    assert started == {"facts", "catalog"}
    assert events[0][0] == "agent.started"
    assert events[-1] == ("agent.completed", {"id": "supervisor", "count": 2})
    assert {data["id"] for kind, data in events if kind == "worker.completed"} == {
        "sales_agent",
        "finance_agent",
    }
    assert len([1 for kind, _ in events if kind == "tool.completed"]) == 2


async def test_simple_question_never_fetches_unrelated_prices() -> None:
    async def read(source):
        assert source == "facts"
        return {"subject": "retur"}

    events = [event async for event in analyze("Apa syarat retur?", read)]
    assert [data["id"] for kind, data in events if kind == "tool.started"] == ["facts"]
    assert events[-1][1]["count"] == 1
