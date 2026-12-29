from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.execution.approval_gate import Approval, Proposal, require_approval

NOW = datetime.now(UTC)
TARGET = Proposal(uuid4(), uuid4(), 3, "v2", uuid4())
APPROVAL = Approval(
    uuid4(), TARGET.tenant_id, TARGET, uuid4(), "approved", NOW + timedelta(seconds=1)
)


def test_approval_binds_decision_to_exact_proposal() -> None:
    assert require_approval(TARGET, APPROVAL, now=NOW) == APPROVAL.decision_id


@pytest.mark.parametrize(
    "approval",
    [
        None,
        replace(APPROVAL, tenant_id=uuid4()),
        replace(APPROVAL, decision="pending"),
        replace(APPROVAL, expires_at=NOW),
        replace(APPROVAL, expires_at=NOW.replace(tzinfo=None)),
        replace(APPROVAL, actor_id=TARGET.proposer_id),
        replace(APPROVAL, proposal=replace(TARGET, tenant_id=uuid4())),
        replace(APPROVAL, proposal=replace(TARGET, proposal_id=uuid4())),
        replace(APPROVAL, proposal=replace(TARGET, proposal_version=2)),
        replace(APPROVAL, proposal=replace(TARGET, policy_version="v1")),
    ],
)
def test_ineligible_decision_stops_before_dispatch(approval: Approval | None) -> None:
    with pytest.raises(ForbiddenError):
        require_approval(TARGET, approval, now=NOW)
