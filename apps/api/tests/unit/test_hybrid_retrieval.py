from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4, uuid5

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.copilot import answer, snapshot
from oxii.modules.copilot.answer import Answer
from oxii.modules.copilot.snapshot import business_snapshot
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge.retrieval import RankedRevision, fuse_revisions
from oxii.modules.knowledge.search import (
    MAX_VECTOR_DIMENSIONS,
    VECTOR_KIND,
    ScoredCandidate,
)


def test_fusion_rewards_independent_matches_and_ignores_duplicate_chunks():
    tenant = uuid4()
    first, shared, third = (RankedRevision(tenant, uuid4()) for _ in range(3))
    assert fuse_revisions(tenant, [first, first, shared], [third, shared], limit=1) == [
        shared.version_id
    ]
    assert fuse_revisions(tenant, [], [], limit=1) == []


def test_fusion_rejects_foreign_revisions_even_outside_top_k():
    tenant = uuid4()
    item = RankedRevision(tenant, uuid4())
    with pytest.raises(ForbiddenError):
        fuse_revisions(tenant, [item], [item, replace(item, tenant_id=uuid4())], limit=1)
    with pytest.raises(ValueError):
        fuse_revisions(tenant, [item], [], limit=21)


class DeterministicEmbeddingProvider:
    def __init__(self, dimensions: int = 32) -> None:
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


class MemoryContext:
    def __init__(self, *, role: str = "owner") -> None:
        self.actor = SimpleNamespace(tenant_id=uuid4(), role=role)
        self.now = datetime.now(UTC)
        self.records: dict[tuple[str, UUID], dict] = {}

    def require(self, *roles: str) -> None:
        if self.actor.role not in roles:
            raise ForbiddenError()

    async def lookup(self, kind: str, key: UUID) -> dict | None:
        return self.records.get((kind, key))

    async def get(self, kind: str, key: UUID) -> dict:
        record = await self.lookup(kind, key)
        if record is None:
            raise ForbiddenError()
        return record

    async def find(self, kind: str, **filters: str) -> list[dict]:
        rows = []
        for (record_kind, _record_id), payload in sorted(
            self.records.items(), key=lambda item: str(item[0][1])
        ):
            if record_kind == kind and all(
                payload.get(name) == value for name, value in filters.items()
            ):
                rows.append(payload)
        return rows

    async def put(self, kind: str, key: UUID, value: dict) -> None:
        self.records[(kind, key)] = value


def vector_records(ctx: MemoryContext) -> list[tuple[UUID, dict]]:
    return [
        (record_id, payload)
        for (kind, record_id), payload in ctx.records.items()
        if kind == VECTOR_KIND
    ]


async def test_publish_with_embedder_stores_revision_vectors():
    ctx = MemoryContext()
    provider = DeterministicEmbeddingProvider(dimensions=32)
    content = "Retur barang rusak dalam tujuh hari dengan struk belanja"
    command = Publish(
        workspace_slug="shop",
        document_id=uuid4(),
        subject="Retur",
        version=1,
        content=content,
    )
    result = await command.apply_with_vectors(ctx, embedder=provider)
    stored = vector_records(ctx)
    assert result["status"] == "published"
    assert result["indexed_vectors"] == 1
    assert len(stored) == 1
    vector_id, payload = stored[0]
    chunk_id = sha256(content.encode()).hexdigest()
    assert vector_id == uuid5(UUID(result["version_id"]), f"vector:{chunk_id}")
    assert payload["version_id"] == result["version_id"]
    assert payload["document_id"] == str(command.document_id)
    assert payload["chunk_id"] == chunk_id
    assert payload["index"] == 0
    assert payload["dimensions"] == 32
    assert payload["embedding"] == (await provider.embed([content]))[0]
    assert payload["text_digest"] == chunk_id


async def test_publish_without_embedder_stores_no_vectors():
    ctx = MemoryContext()
    command = Publish(
        workspace_slug="shop",
        document_id=uuid4(),
        subject="retur",
        version=1,
        content="Nota asli wajib disertakan saat retur",
    )
    result = await command.apply(ctx)
    assert result["status"] == "published"
    assert "indexed_vectors" not in result
    assert vector_records(ctx) == []


def evidence_row(content: str) -> dict:
    document_id, version_id = uuid4(), uuid4()
    return {
        "document_id": str(document_id),
        "version_id": str(version_id),
        "content": content,
        "published_at": datetime.now(UTC).isoformat(),
        "digest": sha256(content.encode()).hexdigest(),
        "archived_at": None,
    }


async def test_answer_with_embedder_ranks_candidates_semantically(monkeypatch):
    provider = DeterministicEmbeddingProvider()
    content = "Retur dalam tujuh hari dengan bukti pembelian."
    row = evidence_row(content)
    tenant, document, version = uuid4(), UUID(row["document_id"]), UUID(row["version_id"])
    candidate = ScoredCandidate(
        tenant_id=tenant,
        document_id=document,
        version_id=version,
        subject="retur",
        version=1,
        lexical_score=0.25,
        semantic_score=0.9,
    )
    ranking = AsyncMock(return_value=[candidate])
    monkeypatch.setattr(answer, "rank_active_subject_candidates", ranking)
    monkeypatch.setattr(answer, "active_source", AsyncMock(return_value=row))
    ctx = SimpleNamespace(
        actor=SimpleNamespace(tenant_id=tenant),
        require=lambda *roles: None,
        find=AsyncMock(return_value=[]),
    )
    result = await Answer(
        workspace_slug="shop", subject="Retur", question="Bagaimana syarat retur?"
    ).apply(ctx, embedder=provider)
    ranking.assert_awaited_once_with(ctx, "retur", "Bagaimana syarat retur?", embedder=provider)
    assert result["status"] == "answered"
    assert result["sources"] == [str(version)]
    assert result["answer"] == content
    assert result["citations"][0]["quote"] == content


async def test_answer_without_embedder_keeps_the_lexical_fallback(monkeypatch):
    content = "Retur dalam tujuh hari dengan bukti pembelian."
    row = evidence_row(content)
    tenant, version = uuid4(), UUID(row["version_id"])
    ranking = AsyncMock()
    monkeypatch.setattr(answer, "rank_active_subject_candidates", ranking)
    monkeypatch.setattr(answer, "active_source", AsyncMock(return_value=row))
    find = AsyncMock(return_value=[{"version_id": str(version)}])
    ctx = SimpleNamespace(
        actor=SimpleNamespace(tenant_id=tenant),
        require=lambda *roles: None,
        find=find,
    )
    result = await Answer(workspace_slug="shop", question="Syarat retur?").apply(ctx)
    ranking.assert_not_awaited()
    find.assert_awaited_once_with("document", subject="retur")
    assert result["sources"] == [str(version)]
    assert result["answer"] == content


async def test_business_snapshot_forwards_the_embedder_to_answer(monkeypatch):
    captured: dict = {}

    class RecordingAnswer:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

        async def apply(self, ctx: object, *, embedder: object = None) -> dict:
            captured["embedder"] = embedder
            return {"citations": [], "answer": "Retur dalam tujuh hari."}

    monkeypatch.setattr(snapshot, "Answer", RecordingAnswer)
    provider = DeterministicEmbeddingProvider()
    ctx = SimpleNamespace(
        actor=SimpleNamespace(tenant_id=uuid4(), role="owner"),
        require=lambda *roles: None,
        now=datetime.now(UTC),
        db=SimpleNamespace(scalars=AsyncMock(return_value=["retur"])),
    )
    first = await business_snapshot(ctx, "Apa syarat retur?", embedder=provider)
    assert captured["embedder"] is provider
    assert captured["subject"] == "retur"
    assert first["subject"] == "retur"
    assert first["answer"] == "Retur dalam tujuh hari."
    assert first["sources"] == []
    captured.clear()
    second = await business_snapshot(ctx, "Apa syarat retur?")
    assert captured["embedder"] is None
    assert second["subject"] == "retur"
