from __future__ import annotations

from typing import Any, Protocol, TypedDict

from oxii.infrastructure.llm.base import ReasoningOutput

GRAPH_VERSION = "1.0.0"


class AgentState(TypedDict, total=False):
    job_id: str
    tenant_id: str
    user_id: str
    thread_id: str
    task: str
    intent: str
    business_context: dict[str, Any]
    selected_agent: str
    retrieved_evidence: list[dict[str, Any]]
    plan: dict[str, Any]
    result: dict[str, Any] | None
    evaluation: dict[str, Any]
    errors: list[dict[str, Any]]
    requires_approval: bool
    iteration_count: int
    max_iterations: int


class EventRecorder(Protocol):
    async def record(
        self,
        *,
        event_type: str,
        workflow_node: str | None = None,
        message: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None: ...


class NullEventRecorder:
    async def record(
        self,
        *,
        event_type: str,
        workflow_node: str | None = None,
        message: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        return None


def validate_reasoning_result(value: Any) -> tuple[bool, ReasoningOutput | None]:
    try:
        output = ReasoningOutput.model_validate(value)
    except Exception:
        return False, None
    valid = bool(output.summary.strip()) and 0.0 <= output.confidence <= 1.0
    return valid, output if valid else None
