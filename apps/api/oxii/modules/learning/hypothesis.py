from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity


@dataclass(frozen=True, slots=True)
class Evaluation:
    tenant_id: UUID
    outcome_id: UUID
    proposal_id: UUID
    metric_id: UUID
    observed_at: datetime
    source_version: int
    status: str


@dataclass(frozen=True, slots=True)
class HypothesisDraft:
    evidence: Evaluation
    analyst_id: UUID
    text: str


def draft_hypothesis(
    evaluation: Evaluation | None,
    actor: Identity,
    text: str,
    expected_version: int,
) -> HypothesisDraft:
    if actor.role not in {"analyst", "owner"} or (
        evaluation and evaluation.tenant_id != actor.tenant_id
    ):
        raise ForbiddenError("Analyst access denied")
    if (
        evaluation is None
        or evaluation.status != "completed"
        or evaluation.observed_at.utcoffset() is None
        or evaluation.source_version != expected_version
        or expected_version < 1
        or not text.strip()
    ):
        raise ValueError("Hypothesis requires a completed, current evaluation and a statement")
    return HypothesisDraft(evaluation, actor.user_id, text.strip())
