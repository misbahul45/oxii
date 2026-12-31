from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class RankedRevision:
    tenant_id: UUID
    version_id: UUID


def fuse_revisions(
    tenant_id: UUID,
    lexical: Sequence[RankedRevision],
    semantic: Sequence[RankedRevision],
    *,
    limit: int,
) -> list[UUID]:
    if not 1 <= limit <= 20 or max(len(lexical), len(semantic)) > 100:
        raise ValueError("Retrieval budget exceeded")
    scores: dict[UUID, float] = defaultdict(float)
    for ranking in (lexical, semantic):
        for rank, revision in enumerate(dict.fromkeys(ranking), start=1):
            if revision.tenant_id != tenant_id:
                raise ForbiddenError("Revision belongs to another business")
            scores[revision.version_id] += 1 / (60 + rank)
    return sorted(scores, key=lambda key: (-scores[key], key))[:limit]
