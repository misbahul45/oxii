from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.learning.review import ReviewInput, review_hypothesis

ACTOR = Identity(uuid4(), uuid4(), "a@example.test", "analyst", "session", uuid4())
ITEM = ReviewInput(ACTOR.tenant_id, uuid4(), uuid4(), 1, "v1", True, True)
NOW = datetime.now(UTC)


def test_review_records_evidence_without_activating_policy() -> None:
    result = review_hypothesis(ITEM, ACTOR, "v1", "accept", NOW)
    assert result.reviewer_id == ACTOR.user_id
    assert result.source == ITEM
    assert result.decision == "accept"
    assert result.reviewed_at == NOW


def test_review_requires_access_evidence_and_current_policy() -> None:
    for denied in (replace(ACTOR, role="viewer"), replace(ACTOR, tenant_id=uuid4())):
        with pytest.raises(ForbiddenError):
            review_hypothesis(ITEM, denied, "v1", "accept", NOW)
    for bad in (
        replace(ITEM, sufficient=False),
        replace(ITEM, policy_approved=False),
        replace(ITEM, policy_version="v2"),
    ):
        with pytest.raises(ValueError):
            review_hypothesis(bad, ACTOR, "v1", "accept", NOW)
    with pytest.raises(ValueError):
        review_hypothesis(ITEM, ACTOR, "v1", "activate", NOW)
