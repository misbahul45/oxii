import operator
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Annotated, TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from oxii.modules.agents.registry import select_default_agent
from oxii.modules.orchestration.policies import classify_intent
from oxii.modules.workspace.operations import Data


class Analysis(TypedDict):
    question: str
    completed: Annotated[list[str], operator.add]


class Assignment(TypedDict):
    agent: str
    source: str


def supervise(state: Analysis) -> Data:
    get_stream_writer()(("agent.started", {"id": "supervisor", "label": "Koordinasi analisis"}))
    return {"completed": []}


def route(state: Analysis) -> list[Send]:
    question = state["question"].casefold()
    pricing = bool(re.search(r"\b(harga|simulasi|simulasikan|margin)\b", question))
    sales = bool(re.search(r"\b(omzet|pendapatan|penjualan|pemasukan)\b", question))
    assignments = []
    if sales or not pricing:
        agent, _ = select_default_agent("sales" if sales else classify_intent(question))
        assignments.append(Send("specialist", {"agent": agent, "source": "facts"}))
    if pricing:
        assignments.append(
            Send("specialist", {"agent": select_default_agent("finance")[0], "source": "catalog"})
        )
    return assignments


def aggregate(state: Analysis) -> Data:
    get_stream_writer()(("agent.completed", {"id": "supervisor", "count": len(state["completed"])}))
    return {"completed": []}


async def analyze(
    question: str, read: Callable[[str], Awaitable[Data]]
) -> AsyncIterator[tuple[str, Data]]:
    async def specialist(state: Assignment) -> Data:
        publish = get_stream_writer()
        agent = state["agent"]
        source = state["source"]
        label = "Periksa harga aktif" if source == "catalog" else "Periksa data usaha"
        role = {"finance_agent": "Analisis harga", "sales_agent": "Analisis penjualan"}.get(
            agent, "Analisis sumber"
        )
        publish(("worker.started", {"id": agent, "parent_id": "supervisor", "label": role}))
        publish(("tool.started", {"id": source, "parent_id": agent, "label": label}))
        evidence = await read(source)
        publish(("tool.completed", {"id": source, **evidence}))
        publish(("worker.completed", {"id": agent}))
        return {"completed": [agent]}

    graph = StateGraph(Analysis)
    graph.add_node("supervisor", supervise)
    graph.add_node("specialist", specialist, input_schema=Assignment)
    graph.add_node("aggregate", aggregate)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route)
    graph.add_edge("specialist", "aggregate")
    graph.add_edge("aggregate", END)
    async for event in graph.compile().astream(
        {"question": question, "completed": []}, stream_mode="custom"
    ):
        if not isinstance(event, tuple) or len(event) != 2:
            raise ValueError("Unexpected analysis event")
        kind, payload = event
        if not isinstance(kind, str) or not isinstance(payload, dict):
            raise ValueError("Invalid analysis event")
        yield kind, payload
