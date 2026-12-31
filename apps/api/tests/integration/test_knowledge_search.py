from collections.abc import Sequence
from hashlib import sha256
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge.search import (
    MAX_VECTOR_DIMENSIONS,
    rank_active_subject_candidates,
    store_revision_vectors,
)
from oxii.modules.knowledge.withdraw import Archive
from oxii.modules.workspace.operations import Context, open_context
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


class DeterministicEmbeddingProvider:
    """Offline feature-hashing embedder: deterministic, isolated, no external calls."""

    def __init__(self, dimensions: int = 64) -> None:
        assert 1 <= dimensions <= MAX_VECTOR_DIMENSIONS
        self.dimensions = dimensions

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in text.casefold().split():
            digest = sha256(token.encode()).digest()
            vector[int.from_bytes(digest[:8], "big") % self.dimensions] += 1.0
        return vector


class OversizedEmbeddingProvider:
    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [[0.0] * (MAX_VECTOR_DIMENSIONS + 1) for _ in texts]


async def _context(shop: Shop, role: str = "owner") -> Context:
    actor = await shop.actor(role)
    await shop.db.flush()
    return await open_context(shop.db, actor, shop.tenant.slug)


async def test_hybrid_ranks_only_active_exact_subject_candidates_of_own_tenant() -> None:
    engine = create_engine(get_settings())
    async with AsyncSession(engine) as db:
        shop, other = Shop(db), Shop(db)
        provider = DeterministicEmbeddingProvider()
        doc_a, doc_b, doc_c = uuid4(), uuid4(), uuid4()
        a1 = await shop.run(
            "editor",
            Publish,
            document_id=doc_a,
            subject="retur",
            version=1,
            content="Retur barang rusak dalam empat belas hari dengan struk belanja",
        )
        b1 = await shop.run(
            "editor",
            Publish,
            document_id=doc_b,
            subject="Retur",
            version=1,
            content="Kebijakan retur pelanggan: pengembalian dana penuh",
        )
        await shop.run(
            "editor",
            Publish,
            document_id=doc_c,
            subject="pengiriman",
            version=1,
            content="Retur pengiriman ekspedisi kargo retur",
        )
        await other.run(
            "editor",
            Publish,
            document_id=uuid4(),
            subject="retur",
            version=1,
            content="Dokumen milik tenant lain",
        )
        ctx = await _context(shop)
        a1_id, b1_id = UUID(a1["version_id"]), UUID(b1["version_id"])
        assert await store_revision_vectors(ctx, a1_id, embedder=provider) == 1
        assert await store_revision_vectors(ctx, b1_id, embedder=provider) == 1
        assert await store_revision_vectors(ctx, b1_id, embedder=provider) == 1
        results = await rank_active_subject_candidates(
            ctx, "RETUR", "retur pengembalian dana", embedder=provider, limit=5
        )
        ids = [item.version_id for item in results]
        assert set(ids) == {a1_id, b1_id}
        assert ids[0] == b1_id
        by_doc = {item.document_id: item for item in results}
        assert by_doc[doc_b].lexical_score > 0
        assert by_doc[doc_a].lexical_score == 0.0
        assert by_doc[doc_b].semantic_score > by_doc[doc_a].semantic_score > 0
        assert all(item.subject == "retur" for item in results)
        assert all(item.tenant_id == ctx.actor.tenant_id for item in results)


async def test_superseded_and_archived_versions_fail_active_revalidation() -> None:
    engine = create_engine(get_settings())
    async with AsyncSession(engine) as db:
        shop = Shop(db)
        provider = DeterministicEmbeddingProvider()
        doc = uuid4()
        v1 = await shop.run(
            "editor",
            Publish,
            document_id=doc,
            subject="retur",
            version=1,
            content="alpha beta gamma retur edisi satu",
        )
        v1_id = UUID(v1["version_id"])
        ctx = await _context(shop)
        assert await store_revision_vectors(ctx, v1_id, embedder=provider) == 1
        ranked = await rank_active_subject_candidates(
            ctx, "retur", "retur alpha", embedder=provider, limit=5
        )
        assert [item.version_id for item in ranked] == [v1_id]
        v2 = await shop.run(
            "editor",
            Publish,
            document_id=doc,
            subject="retur",
            version=2,
            content="alpha beta gamma retur edisi dua",
        )
        v2_id = UUID(v2["version_id"])
        with pytest.raises(ValueError):
            await store_revision_vectors(ctx, v1_id, embedder=provider)
        ranked = await rank_active_subject_candidates(
            ctx, "retur", "retur alpha", embedder=provider, limit=5
        )
        assert [item.version_id for item in ranked] == [v2_id]
        await shop.run("editor", Archive, document_id=doc, version_id=v2_id)
        ranked = await rank_active_subject_candidates(
            ctx, "retur", "retur alpha", embedder=provider, limit=5
        )
        assert [item.version_id for item in ranked] == [v1_id]


async def test_rank_rejects_bad_input_roles_and_provider_output() -> None:
    engine = create_engine(get_settings())
    async with AsyncSession(engine) as db:
        shop = Shop(db)
        provider = DeterministicEmbeddingProvider()
        doc = uuid4()
        published = await shop.run(
            "editor",
            Publish,
            document_id=doc,
            subject="retur",
            version=1,
            content="kebijakan retur pengembalian dana",
        )
        ctx = await _context(shop)
        await store_revision_vectors(ctx, UUID(published["version_id"]), embedder=provider)
        with pytest.raises(ValueError):
            await rank_active_subject_candidates(ctx, "", "retur", embedder=provider)
        with pytest.raises(ValueError):
            await rank_active_subject_candidates(ctx, "retur", "", embedder=provider)
        with pytest.raises(ValueError):
            await rank_active_subject_candidates(ctx, "retur", "retur", embedder=provider, limit=0)
        with pytest.raises(ValueError):
            await rank_active_subject_candidates(ctx, "retur", "retur", embedder=provider, limit=21)
        with pytest.raises(ValueError):
            await rank_active_subject_candidates(
                ctx, "retur", "retur", embedder=OversizedEmbeddingProvider()
            )
        with pytest.raises(ForbiddenError):
            member_ctx = await _context(shop, "member")
            await rank_active_subject_candidates(member_ctx, "retur", "retur", embedder=provider)
