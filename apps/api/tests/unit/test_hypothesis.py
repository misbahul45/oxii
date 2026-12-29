from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.learning.hypothesis import Evaluation, draft_hypothesis

EVIDENCE = Evaluation(uuid4(), uuid4(), uuid4(), uuid4(), datetime.now(UTC), 3, "completed")
ACTOR = Identity(uuid4(), EVIDENCE.tenant_id, "a@example.test", "analyst", "session", uuid4())


def test_draft_preserves_exact_evidence_and_analyst() -> None:
    result = draft_hypothesis(EVIDENCE, ACTOR, "  Periksa waktu  ", 3)
    assert result.evidence == EVIDENCE
    assert result.analyst_id == ACTOR.user_id
    assert result.text == "Periksa waktu"


def test_draft_requires_analyst_from_evaluation_tenant() -> None:
    for actor in (replace(ACTOR, tenant_id=uuid4()), replace(ACTOR, role="viewer")):
        with pytest.raises(ForbiddenError):
            draft_hypothesis(EVIDENCE, actor, "Periksa waktu", 3)


@pytest.mark.parametrize(
    "source",
    [
        None,
        replace(EVIDENCE, status="pending"),
        replace(EVIDENCE, observed_at=datetime(2026, 1, 1)),
        replace(EVIDENCE, source_version=2),
    ],
)
def test_incomplete_or_changed_evidence_blocks_draft(source: Evaluation | None) -> None:
    with pytest.raises(ValueError):
        draft_hypothesis(source, ACTOR, "Periksa waktu", 3)
