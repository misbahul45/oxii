"""Bounded LangGraph workflow for the initial OXII reasoning agent."""

from __future__ import annotations

from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from oxii.infrastructure.llm.base import (
    ProviderError,
    ReasoningProvider,
    ReasoningRequest,
)
from oxii.modules.agents.registry import select_default_agent
from oxii.modules.orchestration.policies import (
    classify_intent,
    evaluate_result,
    next_step_after_evaluation,
)
from oxii.modules.orchestration.state import (
    GRAPH_VERSION,
    AgentState,
    EventRecorder,
    NullEventRecorder,
)


def build_graph(
    *,
    provider: ReasoningProvider,
    checkpointer: BaseCheckpointSaver[str] | None = None,
    recorder: EventRecorder | None = None,
) -> Any:
    events: EventRecorder = recorder or NullEventRecorder()

    async def validate_input(state: AgentState) -> dict[str, Any]:
        await events.record(event_type="workflow_node", workflow_node="validate_input")
        task = str(state.get("task", "")).strip()
        errors: list[dict[str, Any]] = []
        if not task:
            errors.append({"code": "EMPTY_TASK", "message": "Task must not be empty"})
        elif len(task) > 20000:
            errors.append(
                {"code": "TASK_TOO_LONG", "message": "Task exceeds maximum length"}
            )
        max_iterations = int(state.get("max_iterations", 3))
        max_iterations = max(1, min(max_iterations, 5))
        return {
            "task": task,
            "errors": errors,
            "max_iterations": max_iterations,
            "iteration_count": int(state.get("iteration_count", 0)),
            "requires_approval": False,
            "retrieved_evidence": list(state.get("retrieved_evidence", [])),
        }

    async def classify_intent_node(state: AgentState) -> dict[str, Any]:
        await events.record(event_type="workflow_node", workflow_node="classify_intent")
        intent = classify_intent(state["task"])
        return {"intent": intent}

    async def load_business_context(state: AgentState) -> dict[str, Any]:
        await events.record(
            event_type="workflow_node", workflow_node="load_business_context"
        )
        # The Business Digital Twin is a planned extension point; the starter uses
        # a clearly labelled tenant-scoped default context rather than fake data.
        context = {
            "tenant_id": state.get("tenant_id", ""),
            "context_source": "starter_default",
            "business_twin_connected": False,
        }
        return {"business_context": context}

    async def route_agent(state: AgentState) -> dict[str, Any]:
        await events.record(event_type="workflow_node", workflow_node="route_agent")
        selected_agent, specialist_hint = select_default_agent(state.get("intent", "general"))
        plan = {
            "selected_agent": selected_agent,
            "specialist_hint": specialist_hint,
            "note": (
                "Only the business_reasoner agent is operational in the starter."
                if specialist_hint
                else "Default operational agent selected."
            ),
        }
        return {"selected_agent": selected_agent, "plan": plan}

    async def execute_reasoning(state: AgentState) -> dict[str, Any]:
        iteration = int(state.get("iteration_count", 0)) + 1
        await events.record(
            event_type="workflow_node",
            workflow_node="execute_reasoning",
            payload={"iteration": iteration, "provider": provider.name},
        )
        try:
            output = await provider.generate_structured(
                ReasoningRequest(
                    task=state["task"],
                    intent=state.get("intent", "general"),
                    selected_agent=state.get("selected_agent", "business_reasoner"),
                    business_context=state.get("business_context", {}),
                    iteration=iteration,
                )
            )
        except ProviderError as exc:
            return {
                "iteration_count": iteration,
                "errors": [{"code": exc.code, "message": exc.message}],
                "result": None,
            }
        except Exception as exc:
            return {
                "iteration_count": iteration,
                "errors": [
                    {
                        "code": "LLM_PROVIDER_ERROR",
                        "message": "The language model request failed",
                        "error_type": type(exc).__name__,
                    }
                ],
                "result": None,
            }
        return {
            "iteration_count": iteration,
            "errors": [],
            "result": output.model_dump(),
        }

    async def evaluate_result_node(state: AgentState) -> dict[str, Any]:
        await events.record(
            event_type="workflow_node", workflow_node="evaluate_result"
        )
        evaluation = evaluate_result(state.get("result"), state.get("errors", []))
        await events.record(
            event_type="evaluation_completed",
            workflow_node="evaluate_result",
            payload=evaluation,
        )
        return {"evaluation": evaluation}

    async def persist_final_result(state: AgentState) -> dict[str, Any]:
        await events.record(
            event_type="workflow_node", workflow_node="persist_final_result"
        )
        evaluation = state.get("evaluation", {})
        result = state.get("result")
        if evaluation.get("status") == "completed" and isinstance(result, dict):
            final_result: dict[str, Any] = {
                **result,
                "intent": state.get("intent", "general"),
                "selected_agent": state.get("selected_agent", "business_reasoner"),
                "thread_id": state.get("thread_id", ""),
                "graph_version": GRAPH_VERSION,
                "iteration_count": state.get("iteration_count", 0),
                "evaluation": evaluation,
                "requires_approval": bool(state.get("requires_approval", False)),
            }
        else:
            final_result = {
                "status": "failed",
                "intent": state.get("intent", "general"),
                "selected_agent": state.get("selected_agent", "business_reasoner"),
                "thread_id": state.get("thread_id", ""),
                "graph_version": GRAPH_VERSION,
                "iteration_count": state.get("iteration_count", 0),
                "evaluation": evaluation,
                "errors": state.get("errors", []),
            }
        return {"result": final_result}

    def route_after_validation(state: AgentState) -> str:
        if state.get("errors"):
            return "persist_final_result"
        return "classify_intent"

    def route_after_evaluation(state: AgentState) -> str:
        return next_step_after_evaluation(
            state.get("evaluation", {}),
            iteration_count=int(state.get("iteration_count", 0)),
            max_iterations=int(state.get("max_iterations", 3)),
        )

    builder: StateGraph[AgentState] = StateGraph(AgentState)
    builder.add_node("validate_input", validate_input)
    builder.add_node("classify_intent", classify_intent_node)
    builder.add_node("load_business_context", load_business_context)
    builder.add_node("route_agent", route_agent)
    builder.add_node("execute_reasoning", execute_reasoning)
    builder.add_node("evaluate_result", evaluate_result_node)
    builder.add_node("persist_final_result", persist_final_result)

    builder.add_edge(START, "validate_input")
    builder.add_conditional_edges(
        "validate_input",
        route_after_validation,
        {
            "classify_intent": "classify_intent",
            "persist_final_result": "persist_final_result",
        },
    )
    builder.add_edge("classify_intent", "load_business_context")
    builder.add_edge("load_business_context", "route_agent")
    builder.add_edge("route_agent", "execute_reasoning")
    builder.add_edge("execute_reasoning", "evaluate_result")
    builder.add_conditional_edges(
        "evaluate_result",
        route_after_evaluation,
        {
            "execute_reasoning": "execute_reasoning",
            "persist_final_result": "persist_final_result",
        },
    )
    builder.add_edge("persist_final_result", END)
    return builder.compile(checkpointer=checkpointer)


def initial_state(
    *,
    job_id: str,
    tenant_id: str,
    user_id: str,
    thread_id: str,
    task: str,
    max_iterations: int = 3,
) -> AgentState:
    return AgentState(
        job_id=job_id,
        tenant_id=tenant_id,
        user_id=user_id,
        thread_id=thread_id,
        task=task,
        intent="",
        business_context={},
        selected_agent="",
        retrieved_evidence=[],
        plan={},
        result=None,
        evaluation={},
        errors=[],
        requires_approval=False,
        iteration_count=0,
        max_iterations=max_iterations,
    )


def graph_config(thread_id: str, max_iterations: int = 3) -> RunnableConfig:
    return {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": max(25, max_iterations * 6 + 10),
    }
