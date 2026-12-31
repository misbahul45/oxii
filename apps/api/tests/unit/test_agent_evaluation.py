from time import perf_counter

import pytest

from oxii.modules.agents.registry import resolve_operational_agent
from oxii.modules.orchestration.context import resolve_context
from oxii.modules.orchestration.graph import build_graph, initial_state
from tests.unit.test_agent_context import SpyProvider, make_job, resolve_kwargs
from tests.unit.test_graph_access import meter

CASES = [
    ("Analisis pesaing di pasar lokal", "business_strategy_agent"),
    ("Tinjau kampanye promosi", "marketing_agent"),
    ("Tinjau omzet penjualan", "sales_agent"),
    ("Analisis retensi pelanggan", "customer_intelligence_agent"),
    ("Bagaimana stok barang?", "operations_agent"),
    ("Hitung margin harga", "finance_agent"),
    ("Apa yang bisa dibantu?", "business_reasoner"),
]


@pytest.mark.unit
@pytest.mark.parametrize(("question", "agent"), CASES)
async def test_verified_specialists_use_one_read_only_model_call(question: str, agent: str) -> None:
    job = make_job()
    provider = SpyProvider()
    context = await resolve_context(**resolve_kwargs(provider=provider))

    async def resolve(identity):
        assert identity == job
        return context

    usage = meter()
    state = initial_state(
        job_id=str(job.job_id),
        tenant_id=str(job.tenant_id),
        user_id=str(job.user_id),
        thread_id="evaluation",
        task=question,
    )
    graph = build_graph(provider=provider, resolve=resolve, usage=usage)
    start = perf_counter()
    result = await graph.ainvoke(state)
    elapsed = (perf_counter() - start) * 1000
    assert result["evaluation"]["status"] == "completed"
    assert result["selected_agent"] == agent
    assert len(provider.requests) == 1
    request = provider.requests[0]
    assert request.selected_agent == agent
    assert request.business_context["allowed_tools"] == []
    assert request.business_context["brief"] == resolve_operational_agent(agent).description
    assert usage.reserve.await_count == usage.finish.await_count == 1
    print(f"{agent} calls=1 elapsed_ms={elapsed:.2f}")
