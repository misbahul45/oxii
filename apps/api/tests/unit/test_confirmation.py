from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.memory.confirmation import PreferenceEvidence, confirm_preference

TENANT = uuid4()
OWNER = uuid4()
PROOF = PreferenceEvidence(TENANT, OWNER, uuid4(), datetime.now(UTC), bytes(32), "IDR", True)


def test_owner_can_confirm_only_the_supported_preference() -> None:
    record = confirm_preference(TENANT, OWNER, "IDR", PROOF, confirmed=True)
    assert record.evidence == PROOF
    assert record.preference == "IDR"
    with pytest.raises(ValueError):
        confirm_preference(TENANT, OWNER, "USD", PROOF, confirmed=True)
    with pytest.raises(ValueError):
        confirm_preference(TENANT, OWNER, "IDR", PROOF, confirmed=False)


def test_evidence_is_scoped_and_must_still_be_available() -> None:
    for denied in (replace(PROOF, tenant_id=uuid4()), replace(PROOF, owner_id=uuid4())):
        with pytest.raises(ForbiddenError):
            confirm_preference(TENANT, OWNER, "IDR", denied, confirmed=True)
    for missing in (None, replace(PROOF, available=False), replace(PROOF, content_digest=b"")):
        with pytest.raises(ValueError):
            confirm_preference(TENANT, OWNER, "IDR", missing, confirmed=True)
