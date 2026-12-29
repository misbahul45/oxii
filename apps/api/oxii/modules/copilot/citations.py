from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Evidence:
    tenant_id: UUID
    document_id: UUID
    document_version_id: UUID
    published_at: datetime
    content_digest: bytes
    content: str
    authorized: bool
    published: bool


@dataclass(frozen=True, slots=True)
class Citation:
    document_id: UUID
    document_version_id: UUID
    quote: str


def cite_return_policy(
    retrieved: Evidence, *, tenant_id: UUID, current: Evidence | None
) -> Citation:
    for snapshot in (retrieved, current):
        if snapshot is not None and (snapshot.tenant_id != tenant_id or not snapshot.authorized):
            raise ForbiddenError("Return policy access denied")
    if (
        current is None
        or not current.published
        or current != retrieved
        or current.published_at.utcoffset() is None
        or not current.content.strip()
        or sha256(current.content.encode()).digest() != current.content_digest
    ):
        raise ValueError("Return policy evidence unavailable")
    return Citation(current.document_id, current.document_version_id, current.content)
