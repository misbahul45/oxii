from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Proposal:
    tenant_id: UUID
    proposal_id: UUID
    proposal_version: int
    policy_version: str
    proposer_id: UUID


@dataclass(frozen=True, slots=True)
class Approval:
    decision_id: UUID
    tenant_id: UUID
    proposal: Proposal
    actor_id: UUID
    decision: str
    expires_at: datetime


def require_approval(proposal: Proposal, approval: Approval | None, *, now: datetime) -> UUID:
    if (
        approval is None
        or approval.tenant_id != proposal.tenant_id
        or approval.decision != "approved"
        or approval.proposal != proposal
        or approval.actor_id == proposal.proposer_id
        or proposal.proposal_version < 1
        or not proposal.policy_version.strip()
        or now.utcoffset() is None
        or approval.expires_at.utcoffset() is None
        or approval.expires_at <= now
    ):
        raise ForbiddenError("A current approval for this proposal is required")
    return approval.decision_id
