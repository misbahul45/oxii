import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.personalization.save import ResetPreferences, SavePreferences
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration

ORDER = ["sales", "overview", "inventory", "finance", "proactive", "learning"]


async def test_preferences_are_user_scoped_and_resettable(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            saved = await shop.run(
                "owner", SavePreferences, card_order=ORDER, density="compact"
            )
            assert saved["card_order"] == ORDER
            assert saved["version"] == 1
            reset = await shop.run("owner", ResetPreferences, expected_version=1)
            assert reset["card_order"] != ORDER
            assert reset["density"] == "comfortable"
            assert reset["version"] == 2
            with pytest.raises(ValueError):
                await shop.run("owner", ResetPreferences, expected_version=1)
    finally:
        await engine.dispose()
