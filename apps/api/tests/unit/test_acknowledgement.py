from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.signals.acknowledgement import Signal, acknowledge

ACTOR = Identity(uuid4(), uuid4(), "user@example.test", "owner", "session", uuid4())
ITEM = Signal(ACTOR.tenant_id, uuid4(), 3, "reviewed")
NOW = datetime.now(UTC)


def test_acknowledge_records_actor_time_and_reason_once() -> None:
    result = acknowledge(ITEM, ACTOR, 3, "  Reviewed  ", NOW)
    assert result.status == "acknowledged"
    assert result.actor_id == ACTOR.user_id
    assert result.recorded_at == NOW
    assert result.reason == "Reviewed"
    assert acknowledge(result, ACTOR, 3, "Reviewed", NOW) == result
    with pytest.raises(ValueError):
        acknowledge(result, ACTOR, 3, "Different", NOW)


def test_acknowledge_rejects_stale_closed_or_unauthorized_input() -> None:
    for status in ["closed", "detected"]:
        with pytest.raises(ValueError):
            acknowledge(replace(ITEM, status=status), ACTOR, 3, "Reviewed", NOW)
    with pytest.raises(ValueError):
        acknowledge(ITEM, ACTOR, 2, "Reviewed", NOW)
    with pytest.raises(ValueError):
        acknowledge(ITEM, ACTOR, 3, " ", NOW)
    for denied in (replace(ACTOR, role="viewer"), replace(ACTOR, tenant_id=uuid4())):
        with pytest.raises(ForbiddenError):
            acknowledge(ITEM, denied, 3, "Reviewed", NOW)
