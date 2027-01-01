from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from oxii.modules.administration.domain import (
    ACTION_ACCOUNT_RESTORED,
    ACTION_ACCOUNT_SUSPENDED,
    ACTION_SUBSCRIPTION_ADJUSTED,
    ACTION_SUPPORT_ACCESS_GRANTED,
    ACTION_SUPPORT_ACCESS_REVOKED,
    ADJUSTMENT_VERIFIED_EVENT,
    REVIEWED_EVENT,
    SUBSCRIPTION_STATUSES,
    SUPPORT_ACCESS_REVOKED_EVENT,
)
from oxii.modules.administration.models import SupportGrant
from oxii.modules.administration.repository import owner_approval_granted

pytestmark = pytest.mark.unit


def _grant(owner_approval: dict | None, subject: uuid.UUID | None = None) -> SupportGrant:
    return SupportGrant(
        tenant_id=uuid.uuid4(),
        subject_user_id=subject or uuid.uuid4(),
        request_id=uuid.uuid4(),
        scope={"resource": "support_tickets"},
        reason="uji",
        status="requested",
        owner_approval=owner_approval,
    )


class TestEventNames:
    def test_event_names_are_versioned(self) -> None:
        assert REVIEWED_EVENT == "administration.reviewed.v1"
        assert SUPPORT_ACCESS_REVOKED_EVENT == "administration.support_access_revoked.v1"
        assert ADJUSTMENT_VERIFIED_EVENT == "adjustments.verified.v1"

    def test_action_names(self) -> None:
        assert ACTION_SUPPORT_ACCESS_GRANTED == "support_access_granted"
        assert ACTION_SUPPORT_ACCESS_REVOKED == "support_access_revoked"
        assert ACTION_ACCOUNT_SUSPENDED == "account.suspended"
        assert ACTION_ACCOUNT_RESTORED == "account.restored"
        assert ACTION_SUBSCRIPTION_ADJUSTED == "subscription.adjusted"


class TestOwnerApproval:
    def test_approved_by_subject(self) -> None:
        subject = uuid.uuid4()
        grant = _grant({"approved": True, "by_user_id": str(subject)}, subject=subject)
        assert owner_approval_granted(grant) is True

    def test_missing_approval(self) -> None:
        assert owner_approval_granted(_grant(None)) is False

    def test_not_approved(self) -> None:
        subject = uuid.uuid4()
        grant = _grant({"approved": False, "by_user_id": str(subject)}, subject=subject)
        assert owner_approval_granted(grant) is False

    def test_approved_by_other_user(self) -> None:
        subject = uuid.uuid4()
        grant = _grant({"approved": True, "by_user_id": str(uuid.uuid4())}, subject=subject)
        assert owner_approval_granted(grant) is False


class TestSubscriptionStatuses:
    def test_expected_statuses(self) -> None:
        assert "ACTIVE" in SUBSCRIPTION_STATUSES
        assert "CANCELED" in SUBSCRIPTION_STATUSES

    def test_now_utc(self) -> None:
        assert datetime.now(UTC).tzinfo is not None
