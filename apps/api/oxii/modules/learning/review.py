from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity


@dataclass(frozen=True, slots=True)
class ReviewInput:
    tenant_id: UUID
    hypothesis_id: UUID
    outcome_id: UUID
    source_version: int
    policy_version: str
    sufficient: bool
    policy_approved: bool


@dataclass(frozen=True, slots=True)
class Review:
    source: ReviewInput
    reviewer_id: UUID
    decision: str
    reviewed_at: datetime


def review_hypothesis(
    item: ReviewInput, actor: Identity, current_policy: str, decision: str, now: datetime
) -> Review:
    if actor.tenant_id != item.tenant_id or actor.role not in {"analyst", "owner"}:
        raise ForbiddenError("Hypothesis review denied")
    if (
        not item.sufficient
        or not item.policy_approved
        or item.source_version < 1
        or not current_policy.strip()
        or item.policy_version != current_policy
        or decision not in {"accept", "reject"}
        or now.utcoffset() is None
    ):
        raise ValueError("Invalid review or insufficient evidence")
    return Review(item, actor.user_id, decision, now)
