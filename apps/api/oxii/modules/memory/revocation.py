from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity


@dataclass(frozen=True, slots=True)
class MemoryState:
    tenant_id: UUID
    owner_id: UUID
    memory_id: UUID
    version: int
    revoked_at: datetime | None = None
    correction: str | None = None

    def usable(self, cached_version: int) -> bool:
        return self.revoked_at is None and self.version == cached_version > 0


def revoke_preference(
    item: MemoryState, actor: Identity, expected_version: int, correction: str, now: datetime
) -> MemoryState:
    if actor.tenant_id != item.tenant_id or actor.user_id != item.owner_id or actor.role != "owner":
        raise ForbiddenError("Memory access denied")
    if not correction.strip() or now.utcoffset() is None:
        raise ValueError("Correction and timezone-aware timestamp required")
    if (
        item.revoked_at is not None
        and item.version == expected_version + 1
        and item.correction == correction.strip()
    ):
        return item
    if not item.usable(expected_version):
        raise ValueError("Preference has changed")
    return replace(item, version=item.version + 1, revoked_at=now, correction=correction.strip())
