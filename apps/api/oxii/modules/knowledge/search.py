from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite, sqrt
from typing import Protocol
from uuid import UUID, uuid5

from sqlalchemy import String, and_, cast, func, literal_column, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement

from oxii.core.config import get_settings
from oxii.modules.copilot.subscription import require_embedding_access
from oxii.modules.knowledge.publish import active_source
from oxii.modules.knowledge.retrieval import RankedRevision, fuse_revisions
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data

VECTOR_KIND = "knowledge_vector"
CHUNK_KIND = "knowledge_chunk"
MAX_SUBJECT_CHARS = 150
MAX_QUERY_CHARS = 1000
MAX_RANK_LIMIT = 20
MAX_RANKING_ITEMS = 100
MAX_VECTOR_DIMENSIONS = 1024
MAX_INDEXED_CHUNKS = 100


class EmbeddingProvider(Protocol):
    async def embed(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...


@dataclass(frozen=True, slots=True)
class ScoredCandidate:
    tenant_id: UUID
    document_id: UUID
    version_id: UUID
    subject: str
    version: int
    lexical_score: float
    semantic_score: float


def normalize_subject(subject: str) -> str:
    normalized = subject.strip().casefold()
    if not 1 <= len(normalized) <= MAX_SUBJECT_CHARS:
        raise ValueError("Subject must be 1 to 150 characters after normalization")
    return normalized


def validate_query(query: str) -> str:
    needle = query.strip()
    if not 1 <= len(needle) <= MAX_QUERY_CHARS:
        raise ValueError("Query must be 1 to 1000 characters")
    return needle


def validated_embeddings(vectors: Sequence[Sequence[float]], *, expected: int) -> list[list[float]]:
    if len(vectors) != expected:
        raise ValueError("Embedding provider returned an unexpected number of vectors")
    result: list[list[float]] = []
    for vector in vectors:
        if not 1 <= len(vector) <= MAX_VECTOR_DIMENSIONS:
            raise ValueError("Embedding dimension budget exceeded")
        if not all(isfinite(value) for value in vector):
            raise ValueError("Embedding contains a non-finite value")
        result.append([float(value) for value in vector])
    return result


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embedding dimension mismatch")
    if len(left) > MAX_VECTOR_DIMENSIONS:
        raise ValueError("Embedding dimension budget exceeded")
    left_norm = sqrt(sum(value * value for value in left))
    right_norm = sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    return dot / (left_norm * right_norm)


async def store_revision_vectors(
    ctx: Context, version_id: UUID, *, embedder: EmbeddingProvider
) -> int:
    ctx.require("owner", "editor")
    row = await active_source(ctx, version_id)
    chunks = sorted(
        await ctx.find(CHUNK_KIND, version_id=str(version_id)),
        key=lambda item: item["index"],
    )
    if chunks:
        entries = [
            (str(chunk["chunk_id"]), chunk["index"], chunk["text"], chunk["digest"])
            for chunk in chunks[:MAX_INDEXED_CHUNKS]
        ]
    else:
        entries = [(sha256(row["content"].encode()).hexdigest(), 0, row["content"], row["digest"])]
    if get_settings().is_production_like:
        await require_embedding_access(ctx)
    vectors = validated_embeddings(
        await embedder.embed([text for _, _, text, _ in entries]), expected=len(entries)
    )
    for (chunk_id, index, text, digest), vector in zip(entries, vectors, strict=True):
        if sha256(text.encode()).hexdigest() != digest:
            raise ValueError("Document integrity check failed")
        await ctx.put(
            VECTOR_KIND,
            uuid5(version_id, f"vector:{chunk_id}"),
            {
                "document_id": row["document_id"],
                "version_id": str(version_id),
                "chunk_id": chunk_id,
                "index": index,
                "text_digest": digest,
                "dimensions": len(vector),
                "embedding": vector,
            },
        )
    return len(entries)


async def _lexical_ranking(
    ctx: Context, subject: str, needle: str
) -> tuple[list[RankedRevision], dict[UUID, float]]:
    document = aliased(WorkspaceRecord)
    revision = aliased(WorkspaceRecord)
    language: ColumnElement[str] = literal_column("'simple'::regconfig", type_=String())
    vector = func.to_tsvector(language, revision.payload["content"].astext)
    query = func.plainto_tsquery(language, needle)
    rank: ColumnElement[float] = func.ts_rank(vector, query)
    statement = (
        select(revision.id, rank)
        .join(
            document,
            and_(
                document.tenant_id == revision.tenant_id,
                document.kind == "document",
                document.payload["version_id"].astext == cast(revision.id, String),
                document.id.cast(String) == revision.payload["document_id"].astext,
            ),
        )
        .where(
            revision.tenant_id == ctx.actor.tenant_id,
            revision.kind == "revision",
            revision.payload["archived_at"].astext.is_(None),
            document.payload["subject"].astext == subject,
            vector.op("@@")(query),
        )
        .order_by(rank.desc(), revision.id)
        .limit(MAX_RANKING_ITEMS)
    )
    rows = (await ctx.db.execute(statement)).all()
    scores = {row[0]: float(row[1]) for row in rows}
    return [RankedRevision(ctx.actor.tenant_id, key) for key in scores], scores


async def _active_subject_version_ids(ctx: Context, subject: str) -> list[UUID]:
    document = aliased(WorkspaceRecord)
    revision = aliased(WorkspaceRecord)
    statement = (
        select(revision.id)
        .join(
            document,
            and_(
                document.tenant_id == revision.tenant_id,
                document.kind == "document",
                document.payload["version_id"].astext == cast(revision.id, String),
                document.id.cast(String) == revision.payload["document_id"].astext,
            ),
        )
        .where(
            revision.tenant_id == ctx.actor.tenant_id,
            revision.kind == "revision",
            revision.payload["archived_at"].astext.is_(None),
            document.payload["subject"].astext == subject,
        )
        .order_by(revision.id)
    )
    return list((await ctx.db.scalars(statement)).all())


async def _semantic_ranking(
    ctx: Context, version_ids: Sequence[UUID], query_vector: Sequence[float]
) -> tuple[list[RankedRevision], dict[UUID, float]]:
    tenant = ctx.actor.tenant_id
    if not version_ids:
        return [], {}
    wanted = set(version_ids)
    rows = (
        await ctx.db.scalars(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == tenant,
                WorkspaceRecord.kind == VECTOR_KIND,
                WorkspaceRecord.payload["version_id"].astext.in_(
                    [str(version_id) for version_id in version_ids]
                ),
            )
        )
    ).all()
    best: dict[UUID, float] = {}
    seen: dict[UUID, int] = defaultdict(int)
    for row in rows:
        version_id = UUID(row["version_id"])
        if version_id not in wanted:
            continue
        seen[version_id] += 1
        if seen[version_id] > MAX_INDEXED_CHUNKS:
            raise ValueError("Indexed vector budget exceeded")
        embedding = validated_embeddings([row["embedding"]], expected=1)[0]
        score = cosine_similarity(query_vector, embedding)
        if version_id not in best or score > best[version_id]:
            best[version_id] = score
    ordered = sorted(best, key=lambda key: (-best[key], key))[:MAX_RANKING_ITEMS]
    return [RankedRevision(tenant, key) for key in ordered], best


async def _revalidate_active(ctx: Context, version_id: UUID) -> tuple[Data, Data] | None:
    row = await ctx.lookup("revision", version_id)
    if row is None:
        return None
    document = await ctx.lookup("document", UUID(row["document_id"]))
    if document is None or document.get("version_id") != str(version_id) or row.get("archived_at"):
        return None
    if sha256(row["content"].encode()).hexdigest() != row["digest"]:
        raise ValueError("Document integrity check failed")
    return row, document


async def rank_active_subject_candidates(
    ctx: Context,
    subject: str,
    query: str,
    *,
    embedder: EmbeddingProvider,
    limit: int = 5,
) -> list[ScoredCandidate]:
    ctx.require("owner", "editor")
    normalized = normalize_subject(subject)
    needle = validate_query(query)
    if not 1 <= limit <= MAX_RANK_LIMIT:
        raise ValueError("Ranking limit must be between 1 and 20")
    tenant = ctx.actor.tenant_id
    if get_settings().is_production_like:
        await require_embedding_access(ctx)
    query_vector = validated_embeddings(await embedder.embed([needle]), expected=1)[0]
    lexical, lexical_scores = await _lexical_ranking(ctx, normalized, needle)
    candidate_ids = await _active_subject_version_ids(ctx, normalized)
    semantic, semantic_scores = await _semantic_ranking(ctx, candidate_ids, query_vector)
    fused = fuse_revisions(tenant, lexical, semantic, limit=limit)
    results: list[ScoredCandidate] = []
    for version_id in fused:
        revalidated = await _revalidate_active(ctx, version_id)
        if revalidated is None:
            continue
        row, document = revalidated
        results.append(
            ScoredCandidate(
                tenant_id=tenant,
                document_id=UUID(row["document_id"]),
                version_id=version_id,
                subject=document["subject"],
                version=int(row["version"]),
                lexical_score=lexical_scores.get(version_id, 0.0),
                semantic_score=semantic_scores.get(version_id, 0.0),
            )
        )
    return results
