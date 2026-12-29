from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.cancellation import ProposalState, cancel

ACTOR = Identity(uuid4(), uuid4(), "user@example.test", "manager", "session", uuid4())
ITEM = ProposalState(ACTOR.tenant_id, uuid4(), 3, "proposed")
NOW = datetime.now(UTC)


def test_cancel_records_actor_time_and_reason_once() -> None:
    result = cancel(ITEM, ACTOR, 3, "  Reviewed  ", NOW)
    assert result.status == "cancelled"
    assert result.actor_id == ACTOR.user_id
    assert result.recorded_at == NOW
    assert result.reason == "Reviewed"
    assert cancel(result, ACTOR, 3, "Reviewed", NOW) == result
    with pytest.raises(ValueError):
        cancel(result, ACTOR, 3, "Different", NOW)


def test_cancel_rejects_stale_closed_or_unauthorized_input() -> None:
    for status in ["approved", "executed", "rejected"]:
        with pytest.raises(ValueError):
            cancel(replace(ITEM, status=status), ACTOR, 3, "Reviewed", NOW)
    with pytest.raises(ValueError):
        cancel(ITEM, ACTOR, 2, "Reviewed", NOW)
    with pytest.raises(ValueError):
        cancel(ITEM, ACTOR, 3, " ", NOW)
    for denied in (replace(ACTOR, role="viewer"), replace(ACTOR, tenant_id=uuid4())):
        with pytest.raises(ForbiddenError):
            cancel(ITEM, denied, 3, "Reviewed", NOW)
