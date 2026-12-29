from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Draft:
    tenant_id: UUID
    document_id: UUID
    document_version_id: UUID
    version: int
    content: str


@dataclass(frozen=True, slots=True)
class Publication:
    revision: Draft
    published_at: datetime
    content_digest: bytes


def publish(
    draft: Draft,
    *,
    tenant_id: UUID,
    can_publish: bool,
    current: Publication | None,
    now: datetime,
) -> Publication:
    if not can_publish or draft.tenant_id != tenant_id:
        raise ForbiddenError("Publication denied")
    if not draft.content.strip() or now.utcoffset() is None:
        raise ValueError("Publication requires content and a timezone-aware timestamp")
    expected = 1
    if current is not None:
        previous = current.revision
        if previous.tenant_id != tenant_id:
            raise ForbiddenError("Publication denied")
        if previous == draft:
            return current
        if previous.document_id != draft.document_id:
            raise ValueError("Document mismatch")
        if previous.document_version_id == draft.document_version_id or now < current.published_at:
            raise ValueError("Revision identity or publication time conflict")
        expected = previous.version + 1
    if draft.version != expected:
        raise ValueError("Revision sequence conflict")
    return Publication(draft, now, sha256(draft.content.encode()).digest())
