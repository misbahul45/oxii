from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.answer import Answer
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge.withdraw import Archive
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import HttpShop
from tests.integration.workspace_case import shop_factory as shop_factory


@pytest.mark.integration
@pytest.mark.parametrize("env", [AppEnv.PREVIEW, AppEnv.PRODUCTION])
async def test_deployed_library_requires_verified_user(monkeypatch, env) -> None:
    engine = create_engine(get_settings())
    monkeypatch.setattr(get_settings(), "app_env", env)
    try:
        async with AsyncSession(engine) as db:
            shop = HttpShop(db)
            fields = dict(subject="retur", document_id=uuid4(), version=1, content="Nota asli")
            actor = await shop.actor("USER")
            db.add(
                WorkspaceMembership(tenant_id=actor.tenant_id, user_id=actor.user_id, role="USER")
            )
            for role in ("owner", "editor", "ADMIN", "USER"):
                with pytest.raises(ForbiddenError):
                    await shop.run(role, Publish, **fields)
            await BusinessOwnershipRepository().create_ownership(
                db, tenant_id=actor.tenant_id, owner_user_id=actor.user_id
            )
            result = await shop.run("USER", Publish, **fields)
            assert result["status"] == "published"
            with pytest.raises(ForbiddenError):
                await shop.run("USER", Publish, **fields, workspace_slug="foreign")
    finally:
        await engine.dispose()


@pytest.mark.integration
async def test_verified_user_can_publish_and_recheck_copilot_sources(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.actor("USER")
            db.add(
                WorkspaceMembership(tenant_id=actor.tenant_id, user_id=actor.user_id, role="USER")
            )
            await BusinessOwnershipRepository().create_ownership(
                db, tenant_id=actor.tenant_id, owner_user_id=actor.user_id
            )
            fields = {"subject": "retur", "document_id": uuid4()}
            await shop.run("USER", Publish, **fields, version=1, content="Nota asli")
            latest = await shop.run("USER", Publish, **fields, version=2, content="Nota digital")
            query = {"subject": "retur", "question": "Syarat retur?", "key": str(uuid4())}
            answer = await shop.run("USER", Answer, **query)
            assert answer["sources"] == [latest["version_id"]]
            assert await shop.run("USER", Answer, **query) == answer
            await shop.run(
                "USER", Archive, document_id=fields["document_id"], version_id=latest["version_id"]
            )
            with pytest.raises(ValueError, match="Sources changed"):
                await shop.run("USER", Answer, **query)
    finally:
        await engine.dispose()


@pytest.mark.integration
async def test_same_subject_is_isolated_and_replay_cannot_restore_archived_evidence(
    shop_factory,
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            other = shop_factory(db)
            doc = uuid4()
            fields = {"subject": "retur", "document_id": doc}
            first = await shop.run("owner", Publish, **fields, version=1, content="Nota asli")
            await other.run("owner", Publish, **fields, version=1, content="Bukti kartu")
            second = await shop.run("owner", Publish, **fields, version=2, content="Nota digital")
            query = {"subject": "retur", "question": "Apa syarat retur?"}
            key = str(uuid4())
            answer = await shop.run("owner", Answer, key=key, **query)
            assert answer["sources"] == [second["version_id"]]
            assert answer["citations"][0]["quote"] == "Nota digital"
            await shop.run("owner", Archive, document_id=doc, version_id=second["version_id"])
            with pytest.raises(ValueError, match="Sources changed"):
                await shop.run("owner", Answer, key=key, **query)
            current = await shop.run("owner", Answer, **query)
            assert current["sources"] == [first["version_id"]]
            assert current["answer"] == "Nota asli"
            assert (await other.run("owner", Answer, **query))["answer"] == "Bukti kartu"
    finally:
        await engine.dispose()


@pytest.mark.integration
async def test_copilot_uses_persisted_vectors_with_an_explicit_offline_provider() -> None:
    from uuid import UUID

    from oxii.modules.knowledge.search import store_revision_vectors
    from oxii.modules.workspace.operations import open_context
    from tests.integration.test_knowledge_search import DeterministicEmbeddingProvider
    from tests.integration.workspace_case import Shop

    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            published = await shop.run(
                "owner", Publish, document_id=uuid4(), version=1, subject="retur", content="Nota"
            )
            ctx = await open_context(db, await shop.actor("owner"), shop.tenant.slug)
            provider = DeterministicEmbeddingProvider()
            await store_revision_vectors(ctx, UUID(published["version_id"]), embedder=provider)
            command = Answer(workspace_slug=shop.tenant.slug, question="Nota retur?")
            result = await command.answer_with_evidence(ctx, embedder=provider)
            assert result["sources"] == [published["version_id"]]
            assert result["answer"] == "Nota"
    finally:
        await engine.dispose()
