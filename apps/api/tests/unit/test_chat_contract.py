from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.modules.copilot.contract import ChatRequest, encode_event


def test_client_cannot_supply_scope_or_privileged_events() -> None:
    data = {"conversation_id": uuid4(), "question": "  omzet hari ini  "}
    assert ChatRequest.model_validate(data).question == "omzet hari ini"
    for field in ("tenant_id", "business_id", "role", "events", "tools", "user_id"):
        with pytest.raises(ValidationError):
            ChatRequest.model_validate({**data, field: "injected"})


def test_sse_framing_preserves_text_without_injecting_control_lines() -> None:
    frame = encode_event({"seq": 9, "payload": {"text": "laba\n\ndata: palsu"}})
    assert frame.startswith("id: 9\ndata: ")
    assert frame.endswith("\n\n")
    assert frame.count("\ndata:") == 1
