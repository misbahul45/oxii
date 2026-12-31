from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.foundation.models import Product
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge_graph.link import Link
from oxii.modules.knowledge_graph.resolve import Resolve
from oxii.modules.memory.confirm import Confirm, active_preferences, presentation_hints
from oxii.modules.memory.revoke import Revoke
from oxii.modules.workspace.operations import open_context
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


async def test_graph_and_memory_follow_product_and_source_access(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop, other = shop_factory(db), shop_factory(db)
            await shop.actor("editor")
            await other.actor("editor")
            a, b, foreign = [
                Product(tenant_id=t.id, sku=sku, name="Coffee")
                for t, sku in [(shop.tenant, "A"), (shop.tenant, "B"), (other.tenant, "C")]
            ]
            db.add_all([a, b, foreign])
            await db.flush()
            doc = uuid4()
            source = await shop.run(
                "editor", Publish, document_id=doc, subject="format", content="IDR", version=1
            )
            v = source["version_id"]
            with pytest.raises(ForbiddenError):
                await shop.run("editor", Link, product_id=foreign.id, version_id=v)
            key = str(uuid4())
            link = await shop.run("editor", Link, product_id=a.id, version_id=v, key=key)
            assert link["document_id"] == str(doc)
            args = {"candidate_ids": [a.id, b.id], "version_id": v}
            with pytest.raises(ValueError):
                await shop.run("editor", Resolve, selected_id=foreign.id, **args)
            picked = await shop.run("editor", Resolve, selected_id=b.id, **args)
            assert picked["product_id"] == str(b.id)
            confirm = {"preference": "IDR", "version_id": v, "key": str(uuid4())}
            memory = await shop.run("owner", Confirm, **confirm)
            ctx = await open_context(db, await shop.actor("owner"), shop.tenant.slug)
            assert [item["preference"] for item in await active_preferences(ctx)] == ["IDR"]
            assert await presentation_hints(ctx) == {"currency": "IDR"}
            revoke = {"memory_id": memory["id"], "correction": "Use USD"}
            with pytest.raises(ValueError):
                await shop.run("owner", Revoke, expected_version=2, **revoke)
            assert (await shop.run("owner", Revoke, expected_version=1, **revoke))["version"] == 2
            revoked = await ctx.get("memory", UUID(memory["id"]))
            assert revoked["revoked_by"] == str(ctx.actor.user_id)
            assert await active_preferences(ctx) == []
            assert await presentation_hints(ctx) == {}
            with pytest.raises(ValueError):
                await shop.run("owner", Confirm, **confirm)
            await shop.run(
                "editor", Publish, document_id=doc, subject="format", content="USD", version=2
            )
            with pytest.raises(ValueError):
                await shop.run("editor", Link, product_id=a.id, version_id=v, key=key)
    finally:
        await engine.dispose()
