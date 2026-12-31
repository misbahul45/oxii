from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.modules.orchestration.context import ExecutionPolicy, resolve_context
from oxii.modules.orchestration.gateway import prepare_command
from tests.unit.test_agent_context import make_approval, resolve_kwargs

U = str(uuid4())


@pytest.mark.parametrize(
    ("operation", "command_name", "payload"),
    [
        (
            "signals.review",
            "ReviewSignal",
            {
                "baseline_start": "2026-01-01",
                "baseline_end": "2026-01-08",
                "current_start": "2026-01-08",
                "current_end": "2026-01-15",
            },
        ),
        (
            "actions.propose",
            "Propose",
            {"product_id": U, "amount": 200, "reason": "Retur", "expected_version": 1},
        ),
        (
            "knowledge.publish",
            "Publish",
            {"document_id": U, "subject": "retur", "version": 1, "content": "Bukti"},
        ),
        (
            "signals.acknowledge",
            "Acknowledge",
            {"alert_id": U, "expected_version": 1, "reason": "Cek"},
        ),
        ("execution.execute", "Execute", {"action_id": U}),
        ("actions.cancel", "Cancel", {"action_id": U, "expected_version": 1, "reason": "Biaya"}),
        ("copilot.returns", "AskReturns", {"question": "Apa kebijakan retur?"}),
        ("knowledge_graph.link", "Link", {"product_id": U, "version_id": U}),
        ("memory.confirm", "Confirm", {"preference": "IDR", "version_id": U}),
        ("knowledge.withdraw", "Archive", {"document_id": U, "version_id": U}),
        (
            "learning.draft",
            "DraftHypothesis",
            {"outcome_id": U, "expected_version": 1, "text": "Naik"},
        ),
        ("execution.retry", "Retry", {"execution_id": U}),
        ("copilot.answer", "Answer", {"question": "Apa kebijakan retur?", "subject": "retur"}),
        (
            "knowledge_graph.resolve",
            "Resolve",
            {"version_id": U, "candidate_ids": [U], "selected_id": U},
        ),
        (
            "personalization.save",
            "SavePreferences",
            {
                "card_order": [
                    "overview",
                    "sales",
                    "inventory",
                    "finance",
                    "proactive",
                    "learning",
                ],
                "density": "compact",
            },
        ),
        ("memory.revoke", "Revoke", {"memory_id": U, "expected_version": 1, "correction": "USD"}),
        ("learning.verdict", "ReviewHypothesis", {"hypothesis_id": U, "decision": "reject"}),
        ("personalization.reset", "ResetPreferences", {"expected_version": 1}),
    ],
)
async def test_command_is_bound_to_server_scope(operation, command_name, payload):
    policy = ExecutionPolicy(frozenset({"ai.run", operation}))
    context = await resolve_context(
        **resolve_kwargs(policy=policy, approval_reference=make_approval())
    )
    command = prepare_command(context, operation, payload)
    assert type(command).__name__ == command_name
    assert command.workspace_slug == "verified"
    for field in ("business_id", "tenant_id", "user_id", "workspace_slug", "role"):
        with pytest.raises((ForbiddenError, ValidationError)):
            prepare_command(context, operation, {**payload, field: U})
    denied = await resolve_context(**resolve_kwargs())
    with pytest.raises(ForbiddenError):
        prepare_command(denied, operation, payload)
    if operation.startswith("execution."):
        unconfirmed = await resolve_context(**resolve_kwargs(policy=policy))
        with pytest.raises(ForbiddenError):
            prepare_command(unconfirmed, operation, payload)
