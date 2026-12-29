from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.memory.revocation import MemoryState, revoke_preference

OWNER = Identity(uuid4(), uuid4(), "o@example.test", "owner", "session", uuid4())
ITEM = MemoryState(OWNER.tenant_id, OWNER.user_id, uuid4(), 1)
NOW = datetime.now(UTC)


def test_revoke_invalidates_cached_revision_and_records_correction() -> None:
    assert ITEM.usable(1)
    revoked = revoke_preference(ITEM, OWNER, 1, "changed", NOW)
    assert revoked.version == 2
    assert not revoked.usable(1)
    assert not revoked.usable(2)
    assert revoked.correction == "changed"
    assert revoked.revoked_at == NOW
    assert revoke_preference(revoked, OWNER, 1, "changed", NOW) == revoked


def test_wrong_owner_or_stale_version_cannot_revoke() -> None:
    for actor in (replace(OWNER, user_id=uuid4()), replace(OWNER, tenant_id=uuid4())):
        with pytest.raises(ForbiddenError):
            revoke_preference(ITEM, actor, 1, "changed", NOW)
    with pytest.raises(ValueError):
        revoke_preference(ITEM, OWNER, 2, "changed", NOW)
