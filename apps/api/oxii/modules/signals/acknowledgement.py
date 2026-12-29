from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity


@dataclass(frozen=True, slots=True)
class Signal:
    tenant_id: UUID
    signal_id: UUID
    evidence_version: int
    status: str
    actor_id: UUID | None = None
    reason: str | None = None
    recorded_at: datetime | None = None


def acknowledge(
    item: Signal, actor: Identity, expected_version: int, reason: str, now: datetime
) -> Signal:
    if actor.tenant_id != item.tenant_id or actor.role != "owner":
        raise ForbiddenError("Signal access denied")
    if expected_version < 1 or item.evidence_version != expected_version:
        raise ValueError("Refresh the evidence before continuing")
    if not reason.strip() or now.utcoffset() is None:
        raise ValueError("Reason and timezone-aware timestamp required")
    if (
        item.status == "acknowledged"
        and item.actor_id == actor.user_id
        and item.reason == reason.strip()
        and item.recorded_at is not None
    ):
        return item
    if item.status != "reviewed":
        raise ValueError("Expected reviewed state")
    return replace(
        item,
        status="acknowledged",
        actor_id=actor.user_id,
        reason=reason.strip(),
        recorded_at=now,
    )
