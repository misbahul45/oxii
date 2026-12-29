from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.publication import Draft, publish

TENANT = uuid4()
NOW = datetime.now(UTC)
DRAFT = Draft(TENANT, uuid4(), uuid4(), 1, "Lampirkan nomor pesanan.")


def test_publication_preserves_version_and_digest_on_retry() -> None:
    first = publish(DRAFT, tenant_id=TENANT, can_publish=True, current=None, now=NOW)
    assert first.content_digest == sha256(DRAFT.content.encode()).digest()
    assert first.published_at == NOW
    assert publish(DRAFT, tenant_id=TENANT, can_publish=True, current=first, now=NOW) == first
    second = replace(DRAFT, document_version_id=uuid4(), version=2, content="Revisi")
    for invalid_time in (NOW.replace(tzinfo=None), NOW - timedelta(seconds=1)):
        with pytest.raises(ValueError):
            publish(second, tenant_id=TENANT, can_publish=True, current=first, now=invalid_time)
    updated = publish(second, tenant_id=TENANT, can_publish=True, current=first, now=NOW)
    assert updated.revision == second
    for invalid in (
        DRAFT,
        replace(second, content="Konflik"),
        replace(second, version=3),
        replace(second, version=3, document_id=uuid4(), document_version_id=uuid4()),
    ):
        with pytest.raises(ValueError):
            publish(invalid, tenant_id=TENANT, can_publish=True, current=updated, now=NOW)


def test_rejected_publication_has_no_result() -> None:
    for tenant, allowed in ((uuid4(), True), (TENANT, False)):
        with pytest.raises(ForbiddenError):
            publish(DRAFT, tenant_id=tenant, can_publish=allowed, current=None, now=NOW)
    for invalid in (replace(DRAFT, content="  "), replace(DRAFT, version=0)):
        with pytest.raises(ValueError):
            publish(invalid, tenant_id=TENANT, can_publish=True, current=None, now=NOW)
