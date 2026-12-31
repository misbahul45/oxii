from datetime import UTC, datetime
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from oxii.modules.copilot import answer


@pytest.mark.unit
async def test_exact_quote_does_not_transmit_customer_evidence_to_a_model(monkeypatch):
    tenant, document, version = uuid4(), uuid4(), uuid4()
    content = "Retur dalam tujuh hari dengan bukti pembelian."
    row = {
        "document_id": str(document),
        "version_id": str(version),
        "content": content,
        "published_at": datetime.now(UTC).isoformat(),
        "digest": sha256(content.encode()).hexdigest(),
        "archived_at": None,
    }
    ctx = SimpleNamespace(
        actor=SimpleNamespace(tenant_id=tenant),
        require=lambda *roles: None,
        find=AsyncMock(return_value=[row]),
    )
    source = AsyncMock(return_value=row)
    monkeypatch.setattr(answer, "active_source", source)
    provider = SimpleNamespace(is_mock=False, generate_structured=AsyncMock())
    monkeypatch.setattr(answer, "create_reasoning_provider", lambda _: provider, raising=False)
    result = await answer.Answer(workspace_slug="shop", question="Syarat retur?").apply(ctx)
    provider.generate_structured.assert_not_awaited()
    assert source.await_count == 2
    assert result["answer"] == content
    assert result["sources"] == [str(version)]
