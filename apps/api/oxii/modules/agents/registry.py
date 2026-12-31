from __future__ import annotations

from dataclasses import dataclass

from oxii.core.errors import AppError, ErrorCode


@dataclass(frozen=True, slots=True)
class AgentDefinition:
    id: str
    name: str
    description: str
    status: str
    capabilities: tuple[str, ...]


AGENTS: tuple[AgentDefinition, ...] = (
    AgentDefinition(
        id="business_reasoner",
        name="Business Reasoning Agent",
        description=(
            "Operational starter agent that classifies requests, loads context and "
            "produces structured reasoning through the configured LLM provider."
        ),
        status="operational",
        capabilities=("intent_classification", "business_context", "structured_reasoning"),
    ),
    AgentDefinition(
        id="marketing_agent",
        name="Marketing Agent",
        description="Compare campaign goals, audiences and costs. Do not send or publish messages.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
    AgentDefinition(
        id="sales_agent",
        name="Sales Agent",
        description="Compare sales periods. Never invent revenue or lead data.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
    AgentDefinition(
        id="finance_agent",
        name="Finance Agent",
        description="Explain verified margins. Never change prices or move funds.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
    AgentDefinition(
        id="operations_agent",
        name="Operations Agent",
        description="Identify stock and fulfillment constraints. Never modify inventory or orders.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
    AgentDefinition(
        id="customer_intelligence_agent",
        name="Customer Intelligence Agent",
        description="Analyze anonymized retention data. Never contact customers.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
    AgentDefinition(
        id="business_strategy_agent",
        name="Business Strategy Agent",
        description="Compare dated market sources. Distinguish forecasts from facts.",
        status="operational",
        capabilities=("read_only_analysis", "structured_reasoning"),
    ),
)

DEFAULT_AGENT_ID = "business_reasoner"

_INTENT_AGENT_HINT: dict[str, str] = {
    "marketing": "marketing_agent",
    "sales": "sales_agent",
    "finance": "finance_agent",
    "operations": "operations_agent",
    "customer_intelligence": "customer_intelligence_agent",
    "business_strategy": "business_strategy_agent",
}


def list_agents() -> list[AgentDefinition]:
    return list(AGENTS)


def get_agent(agent_id: str) -> AgentDefinition | None:
    for agent in AGENTS:
        if agent.id == agent_id:
            return agent
    return None


def resolve_operational_agent(agent_id: str | None = None) -> AgentDefinition:
    requested = agent_id or DEFAULT_AGENT_ID
    agent = get_agent(requested)
    if agent is None:
        raise AppError(ErrorCode.VALIDATION_ERROR, f"Unknown agent: {requested}", 422)
    if agent.status != "operational":
        raise AppError(
            ErrorCode.VALIDATION_ERROR,
            f"Agent '{requested}' is planned and not operational yet",
            422,
        )
    return agent


def select_default_agent(intent: str) -> tuple[str, str | None]:
    selected = resolve_operational_agent(_INTENT_AGENT_HINT.get(intent))
    return selected.id, None
