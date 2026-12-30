from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.personalization.save import ResetPreferences, SavePreferences

TENANT = uuid4()
USER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
NOW = datetime.now(UTC)

ORDER = ["sales", "overview", "inventory", "finance", "proactive", "learning"]


class FakeContext:
    def __init__(self, actor: Identity) -> None:
        self.actor = actor
        self.now = NOW
        self.store: dict[tuple[str, str], dict[str, Any]] = {}

    def require(self, *roles: str) -> None:
        if self.actor.role not in roles:
            raise ForbiddenError("Role not allowed")

    async def lookup(self, kind: str, key: Any) -> dict[str, Any] | None:
        record = self.store.get((kind, str(key)))
        return dict(record) if record is not None else None

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = dict(value)


@pytest.mark.asyncio
async def test_save_preferences_persists_user_scoped_order() -> None:
    ctx = FakeContext(USER)
    command = SavePreferences(
        workspace_slug="toko-maju", card_order=ORDER, density="compact"
    )
    result = await command.apply(ctx)
    assert result["card_order"] == ORDER
    assert result["density"] == "compact"
    assert result["version"] == 1
    assert result["user_id"] == str(USER.user_id)


@pytest.mark.asyncio
async def test_save_preferences_rejects_unregistered_cards() -> None:
    ctx = FakeContext(USER)
    command = SavePreferences(
        workspace_slug="toko-maju", card_order=["overview", "unknown"], density="compact"
    )
    with pytest.raises(ValueError, match=r"unregistered|every registered"):
        await command.apply(ctx)


@pytest.mark.asyncio
async def test_reset_restores_defaults_with_version_check() -> None:
    ctx = FakeContext(USER)
    saved = SavePreferences(workspace_slug="toko-maju", card_order=ORDER, density="compact")
    await saved.apply(ctx)
    reset = ResetPreferences(workspace_slug="toko-maju", expected_version=1)
    result = await reset.apply(ctx)
    assert result["density"] == "comfortable"
    assert result["version"] == 2
    stale = ResetPreferences(workspace_slug="toko-maju", expected_version=1)
    with pytest.raises(ValueError, match="Refresh"):
        await stale.apply(ctx)
