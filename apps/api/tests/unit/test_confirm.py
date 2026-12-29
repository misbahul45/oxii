from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.memory import confirm as confirm_module
from oxii.modules.memory.confirm import Confirm

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
VERSION_ID = uuid4()
DOCUMENT_ID = uuid4()
NOW = datetime.now(UTC)
DIGEST = "ef" * 32
PREFERENCE = "dark mode"
SOURCE = {
    "version_id": str(VERSION_ID),
    "document_id": str(DOCUMENT_ID),
    "content": PREFERENCE,
    "subject": "preferred theme",
    "published_at": NOW.isoformat(),
    "digest": DIGEST,
}


class FakeContext:
    def __init__(
        self,
        actor: Identity = OWNER,
        sources: dict[UUID, dict] | None = None,
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        self.sources = sources if sources is not None else {VERSION_ID: SOURCE}
        self.puts: list[tuple[str, UUID, dict]] = []
        self.required: list[tuple[str, ...]] = []

    def require(self, *roles: str) -> None:
        self.required.append(roles)
        if self.actor.role not in roles:
            raise ForbiddenError("Role denied")

    async def get(self, kind: str, key: UUID) -> dict:
        raise ForbiddenError("Unknown kind")

    async def find(self, kind: str, **filters: str) -> list[dict]:
        return []

    async def put(self, kind: str, key: UUID, value: dict) -> None:
        self.puts.append((kind, key, value))


async def fake_active_source(ctx: FakeContext, version_id: UUID) -> dict:
    try:
        return ctx.sources[version_id]
    except KeyError:
        raise ForbiddenError("Evidence unavailable") from None


@pytest.fixture(autouse=True)
def patch_active_source(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(confirm_module, "active_source", fake_active_source)


def make_command(**overrides: object) -> Confirm:
    return Confirm.model_validate(
        {"workspace_slug": "shop", "preference": PREFERENCE, "version_id": VERSION_ID, **overrides}
    )


async def test_confirm_records_reviewable_revocable_memory() -> None:
    ctx = FakeContext()
    result = await make_command().apply(ctx)
    assert result["status"] == "confirmed"
    assert result["preference"] == PREFERENCE
    assert result["version_id"] == str(VERSION_ID)
    assert result["document_id"] == str(DOCUMENT_ID)
    assert result["digest"] == DIGEST
    assert result["version"] == 1
    UUID(result["id"])
    json.dumps(result)
    assert ctx.required == [("owner",)]
    assert len(ctx.puts) == 1
    kind, key, value = ctx.puts[0]
    assert kind == "memory"
    assert str(key) == result["id"]
    assert value["preference"] == PREFERENCE
    assert value["version"] == 1
    assert value["revoked_at"] is None
    json.dumps(value)


async def test_confirm_rejects_preference_not_supported_by_evidence() -> None:
    ctx = FakeContext()
    with pytest.raises(ValueError):
        await make_command(preference="light mode").apply(ctx)
    assert ctx.puts == []


async def test_confirm_rejects_unavailable_evidence_without_side_effects() -> None:
    ctx = FakeContext(sources={})
    with pytest.raises(ForbiddenError):
        await make_command().apply(ctx)
    assert ctx.puts == []


async def test_confirm_rejects_incomplete_evidence_provenance() -> None:
    for bad in ({"digest": "ef" * 16}, {"published_at": "2024-01-01T00:00:00"}):
        source = {**SOURCE, **bad}
        ctx = FakeContext(sources={VERSION_ID: source})
        with pytest.raises(ValueError):
            await make_command().apply(ctx)
        assert ctx.puts == []


async def test_confirm_rejects_wrong_role() -> None:
    member = Identity(uuid4(), TENANT, "member@example.test", "member", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(actor=member))


def test_confirm_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        make_command(bogus="x")
