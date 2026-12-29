from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.memory.revoke import Revoke

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
MEMORY_ID = uuid4()
NOW = datetime.now(UTC)
MEMORY = {
    "id": str(MEMORY_ID),
    "owner_id": str(OWNER.user_id),
    "preference": "dark mode",
    "version": 1,
    "revoked_at": None,
    "correction": None,
}


class FakeContext:
    def __init__(
        self,
        actor: Identity = OWNER,
        memories: dict[UUID, dict] | None = None,
        now: datetime = NOW,
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = now
        self.memories = memories if memories is not None else {MEMORY_ID: dict(MEMORY)}
        self.puts: list[tuple[str, UUID, dict]] = []
        self.required: list[tuple[str, ...]] = []

    def require(self, *roles: str) -> None:
        self.required.append(roles)
        if self.actor.role not in roles:
            raise ForbiddenError("Role denied")

    async def get(self, kind: str, key: UUID) -> dict:
        if kind == "memory":
            record = self.memories.get(key)
            if record is None:
                raise ForbiddenError("Memory unavailable")
            return record
        raise ForbiddenError("Unknown kind")

    async def find(self, kind: str, **filters: str) -> list[dict]:
        return []

    async def put(self, kind: str, key: UUID, value: dict) -> None:
        self.puts.append((kind, key, value))


def make_command(**overrides: object) -> Revoke:
    return Revoke.model_validate(
        {
            "workspace_slug": "shop",
            "memory_id": MEMORY_ID,
            "expected_version": 1,
            "correction": "outdated",
            **overrides,
        }
    )


async def test_revoke_invalidates_memory_and_records_correction() -> None:
    ctx = FakeContext()
    result = await make_command().apply(ctx)
    assert result["status"] == "revoked"
    assert result["id"] == str(MEMORY_ID)
    assert result["version"] == 2
    assert result["correction"] == "outdated"
    assert result["revoked_at"] == NOW.isoformat()
    json.dumps(result)
    assert ctx.required == [("owner",)]
    assert len(ctx.puts) == 1
    kind, key, value = ctx.puts[0]
    assert kind == "memory"
    assert key == MEMORY_ID
    assert value["version"] == 2
    assert value["revoked_at"] == NOW.isoformat()
    assert value["correction"] == "outdated"
    json.dumps(value)


async def test_revoke_replay_with_same_correction_is_idempotent() -> None:
    revoked = {**MEMORY, "version": 2, "revoked_at": NOW.isoformat(), "correction": "outdated"}
    ctx = FakeContext(memories={MEMORY_ID: revoked})
    result = await make_command().apply(ctx)
    assert result["version"] == 2
    assert result["correction"] == "outdated"
    assert ctx.puts[0][2]["version"] == 2


async def test_revoke_rejects_stale_version_without_side_effects() -> None:
    ctx = FakeContext()
    with pytest.raises(ValueError):
        await make_command(expected_version=2).apply(ctx)
    assert ctx.puts == []


async def test_revoke_rejects_changed_memory_and_wrong_owner() -> None:
    revoked_other = {
        **MEMORY,
        "version": 2,
        "revoked_at": NOW.isoformat(),
        "correction": "different",
    }
    with pytest.raises(ValueError):
        await make_command().apply(FakeContext(memories={MEMORY_ID: revoked_other}))
    other_owner = {**MEMORY, "owner_id": str(uuid4())}
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(memories={MEMORY_ID: other_owner}))


async def test_revoke_rejects_missing_memory_and_wrong_role() -> None:
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(memories={}))
    member = Identity(uuid4(), TENANT, "member@example.test", "member", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(actor=member))


async def test_revoke_rejects_blank_correction() -> None:
    ctx = FakeContext()
    with pytest.raises(ValueError):
        await make_command(correction="   ").apply(ctx)
    assert ctx.puts == []


def test_revoke_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        make_command(bogus="x")
