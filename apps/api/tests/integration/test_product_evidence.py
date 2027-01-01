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
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("role", ["owner", "USER"])
async def test_graph_and_memory_follow_product_and_source_access(shop_factory, role) -> None:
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
            with pytest.raises(ForbiddenError):
                await shop.run("viewer", Resolve, selected_id=b.id, **args)
            owner_key = str(uuid4())
            if role == "USER":
                await shop.provision_user()
            else:
                await BusinessOwnershipRepository().create_ownership(
                    db, tenant_id=shop.tenant.id, owner_user_id=(await shop.actor(role)).user_id
                )
            owned_link = await shop.run(role, Link, product_id=b.id, version_id=v)
            assert owned_link["product_id"] == str(b.id)
            resolved = await shop.run(role, Resolve, selected_id=a.id, key=owner_key, **args)
            assert resolved["product_id"] == str(a.id)
            assert resolved == await shop.run(
                role, Resolve, selected_id=a.id, key=owner_key, **args
            )
            async with db.begin_nested() as transaction:
                await BusinessOwnershipRepository().record_conflict(
                    db,
                    user_id=(await shop.actor(role)).user_id,
                    conflict_type="ambiguous_ownership",
                    candidate_tenant_ids=[str(shop.tenant.id)],
                    details={},
                )
                with pytest.raises(ForbiddenError):
                    await shop.run(role, Resolve, selected_id=a.id, key=owner_key, **args)
                await transaction.rollback()
            with pytest.raises(ValueError):
                await shop.run("editor", Resolve, selected_id=foreign.id, **args)
            picked = await shop.run("editor", Resolve, selected_id=b.id, **args)
            assert picked["product_id"] == str(b.id)
            confirm = {"preference": "IDR", "version_id": v, "key": str(uuid4())}
            memory = await shop.run(role, Confirm, **confirm)
            ctx = await open_context(db, await shop.actor(role), shop.tenant.slug)
            assert [item["preference"] for item in await active_preferences(ctx)] == ["IDR"]
            assert await presentation_hints(ctx) == {"currency": "IDR"}
            revoke = {"memory_id": memory["id"], "correction": "Use USD"}
            with pytest.raises(ValueError):
                await shop.run(role, Revoke, expected_version=2, **revoke)
            assert (await shop.run(role, Revoke, expected_version=1, **revoke))["version"] == 2
            revoked = await ctx.get("memory", UUID(memory["id"]))
            assert revoked["revoked_by"] == str(ctx.actor.user_id)
            assert await active_preferences(ctx) == []
            assert await presentation_hints(ctx) == {}
            with pytest.raises(ValueError):
                await shop.run(role, Confirm, **confirm)
            await shop.run(
                "editor", Publish, document_id=doc, subject="format", content="USD", version=2
            )
            with pytest.raises(ValueError):
                await shop.run("editor", Link, product_id=a.id, version_id=v, key=key)
    finally:
        await engine.dispose()
