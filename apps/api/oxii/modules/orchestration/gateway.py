from collections.abc import Mapping
from typing import Any

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.cancel import Cancel
from oxii.modules.actions.propose import Propose
from oxii.modules.copilot.answer import Answer
from oxii.modules.copilot.returns import AskReturns
from oxii.modules.execution.execute import Execute
from oxii.modules.execution.retry import Retry
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge.withdraw import Archive
from oxii.modules.knowledge_graph.link import Link
from oxii.modules.knowledge_graph.resolve import Resolve
from oxii.modules.learning.draft import DraftHypothesis
from oxii.modules.learning.verdict import ReviewHypothesis
from oxii.modules.memory.confirm import Confirm
from oxii.modules.memory.revoke import Revoke
from oxii.modules.orchestration.context import AgentExecutionContext
from oxii.modules.personalization.save import ResetPreferences, SavePreferences
from oxii.modules.signals.acknowledge import Acknowledge
from oxii.modules.signals.review import ReviewSignal
from oxii.modules.workspace.operations import Command

COMMANDS: dict[str, type[Command]] = {
    "signals.review": ReviewSignal,
    "actions.propose": Propose,
    "knowledge.publish": Publish,
    "signals.acknowledge": Acknowledge,
    "execution.execute": Execute,
    "actions.cancel": Cancel,
    "copilot.returns": AskReturns,
    "knowledge_graph.link": Link,
    "memory.confirm": Confirm,
    "knowledge.withdraw": Archive,
    "learning.draft": DraftHypothesis,
    "execution.retry": Retry,
    "copilot.answer": Answer,
    "knowledge_graph.resolve": Resolve,
    "personalization.save": SavePreferences,
    "memory.revoke": Revoke,
    "learning.verdict": ReviewHypothesis,
    "personalization.reset": ResetPreferences,
}


def prepare_command(
    context: AgentExecutionContext,
    operation: str,
    payload: Mapping[str, Any],
) -> Command:
    command = COMMANDS.get(operation)
    if command is None or not context.policy.allows(operation):
        raise ForbiddenError("Operation is not allowed")
    if "workspace_slug" in payload:
        raise ForbiddenError("Business selection is server controlled")
    if operation in {"execution.execute", "execution.retry"} and not context.approval_reference:
        raise ForbiddenError("Confirmation required before execution")
    return command.model_validate({**payload, "workspace_slug": context.business_slug})
