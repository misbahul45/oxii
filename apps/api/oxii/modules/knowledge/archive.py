from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Revision:
    tenant_id: UUID
    document_id: UUID
    version_id: UUID
    version: int
    archived_at: datetime | None = None


def latest_active(history: tuple[Revision, ...], tenant_id: UUID) -> Revision:
    if any(row.tenant_id != tenant_id for row in history):
        raise ForbiddenError("Document access denied")
    if (
        len({row.document_id for row in history}) != 1
        or len({row.version_id for row in history}) != len(history)
        or len({row.version for row in history}) != len(history)
        or any(row.version < 1 for row in history)
    ):
        raise ValueError("Invalid document history")
    active = [row for row in history if row.archived_at is None]
    if not active:
        raise ValueError("Document requires an active revision")
    return max(active, key=lambda row: row.version)


def archive_revision(
    history: tuple[Revision, ...],
    version_id: UUID,
    tenant_id: UUID,
    *,
    can_edit: bool,
    now: datetime,
) -> tuple[Revision, ...]:
    if not can_edit:
        raise ForbiddenError("Archive denied")
    latest_active(history, tenant_id)
    target = next((row for row in history if row.version_id == version_id), None)
    if target is None or now.utcoffset() is None:
        raise ValueError("Known revision and timezone-aware timestamp required")
    if target.archived_at is not None:
        return history
    updated = tuple(replace(row, archived_at=now) if row == target else row for row in history)
    latest_active(updated, tenant_id)
    return updated
