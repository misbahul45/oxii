from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.copilot.access import chat_context
from oxii.modules.copilot.snapshot import business_snapshot
from oxii.modules.knowledge.publish import Publish
from oxii.modules.workspace.operations import ConfigureWorkspace
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


async def test_snapshot_rechecks_document_and_excludes_foreign_sources(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop, other = shop_factory(db), shop_factory(db)
            ctx = await chat_context(db, await shop.actor("owner"))
            await ConfigureWorkspace(
                workspace_slug=shop.tenant.slug, timezone="Asia/Jakarta"
            ).apply(ctx)
            local = uuid4()
            for store, key, text in [(shop, local, "Tujuh hari"), (other, uuid4(), "Asing")]:
                await store.run(
                    "editor", Publish, document_id=key, content=text, subject="retur", version=1
                )
            first = await business_snapshot(ctx, "Apa syarat retur?")
            assert first["sources"][0]["quote"] == "Tujuh hari"
            assert len(first["sources"]) == 1
            await shop.run(
                "editor", Publish, document_id=local, content="Dua hari", subject="retur", version=2
            )
            second = await business_snapshot(ctx, "Bagaimana caranya?", "retur")
            assert second["sources"][0]["quote"] == "Dua hari"
            assert first["sources"] != second["sources"]
            assert (await business_snapshot(ctx, "Apa syarat baru?"))["sources"] == []
            assert (await business_snapshot(ctx, "Omzet hari ini"))["revenue"] == 0
    finally:
        await engine.dispose()
