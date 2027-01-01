from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.knowledge.publish import Publish
from oxii.modules.memory.confirm import Confirm
from oxii.modules.memory.revoke import Revoke
from oxii.modules.personalization.save import ResetPreferences, SavePreferences, current_preferences
from oxii.modules.workspace.operations import open_context
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration

ORDER = ["sales", "overview", "inventory", "finance", "proactive", "learning"]


@pytest.mark.parametrize("role", ["owner", "USER"])
async def test_preferences_are_user_scoped_and_resettable(shop_factory, role) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            if role == "USER":
                await shop.provision_user()
            saved = await shop.run(role, SavePreferences, card_order=ORDER, density="compact")
            assert saved["card_order"] == ORDER
            assert saved["version"] == 1
            key = str(uuid4())
            reset = await shop.run(role, ResetPreferences, expected_version=1, key=key)
            assert await shop.run(role, ResetPreferences, expected_version=1, key=key) == reset
            assert reset["card_order"] != ORDER
            assert reset["density"] == "comfortable"
            assert reset["version"] == 2
            with pytest.raises(ValueError):
                await shop.run(role, ResetPreferences, expected_version=1)
            await shop.run(role, SavePreferences, card_order=ORDER, density="compact")
            with pytest.raises(ValueError):
                await shop.run(role, ResetPreferences, expected_version=1, key=key)
    finally:
        await engine.dispose()


@pytest.mark.parametrize("role", ["owner", "USER"])
async def test_density_hint_is_revocable_and_manual_settings_take_priority(
    shop_factory, role
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            if role == "USER":
                await shop.provision_user()
            doc = await shop.run(
                "editor",
                Publish,
                document_id=uuid4(),
                subject="density",
                content="compact",
                version=1,
            )
            ctx = await open_context(db, await shop.actor(role), shop.tenant.slug)
            confirm = {"preference": "compact", "version_id": doc["version_id"]}
            memory = await shop.run(role, Confirm, **confirm)
            assert (await current_preferences(ctx))["density"] == "compact"
            await shop.run(
                role, Revoke, memory_id=memory["id"], expected_version=1, correction="Batal"
            )
            assert (await current_preferences(ctx))["density"] == "comfortable"
            await shop.run(role, Confirm, **confirm)
            await shop.run(role, SavePreferences, card_order=ORDER, density="comfortable")
            assert (await current_preferences(ctx))["density"] == "comfortable"
    finally:
        await engine.dispose()
