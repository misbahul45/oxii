from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity


@dataclass(frozen=True, slots=True)
class ProposalState:
    tenant_id: UUID
    proposal_id: UUID
    proposal_version: int
    status: str
    actor_id: UUID | None = None
    reason: str | None = None
    recorded_at: datetime | None = None


def cancel(
    item: ProposalState, actor: Identity, expected_version: int, reason: str, now: datetime
) -> ProposalState:
    if actor.tenant_id != item.tenant_id or actor.role not in {"manager", "owner"}:
        raise ForbiddenError("ProposalState access denied")
    if expected_version < 1 or item.proposal_version != expected_version:
        raise ValueError("Refresh the proposal before continuing")
    if not reason.strip() or now.utcoffset() is None:
        raise ValueError("Reason and timezone-aware timestamp required")
    if (
        item.status == "cancelled"
        and item.actor_id == actor.user_id
        and item.reason == reason.strip()
        and item.recorded_at is not None
    ):
        return item
    if item.status != "proposed":
        raise ValueError("Expected proposed state")
    return replace(
        item,
        status="cancelled",
        actor_id=actor.user_id,
        reason=reason.strip(),
        recorded_at=now,
    )
