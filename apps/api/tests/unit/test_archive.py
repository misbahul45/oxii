from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.archive import Revision, archive_revision, latest_active

OLD = Revision(uuid4(), uuid4(), uuid4(), 1)
NEW = replace(OLD, version=2, version_id=uuid4())
NOW = datetime.now(UTC)


def test_archived_revision_keeps_history_but_leaves_search() -> None:
    result = archive_revision((OLD, NEW), OLD.version_id, OLD.tenant_id, can_edit=True, now=NOW)
    assert result[0].archived_at == NOW
    assert latest_active(result, OLD.tenant_id) == NEW
    assert archive_revision(result, OLD.version_id, OLD.tenant_id, can_edit=True, now=NOW) == result


def test_other_documents_cannot_supply_a_replacement() -> None:
    for invalid in (replace(NEW, document_id=uuid4()), replace(NEW, archived_at=NOW)):
        with pytest.raises(ValueError):
            archive_revision((OLD, invalid), OLD.version_id, OLD.tenant_id, can_edit=True, now=NOW)
    with pytest.raises(ForbiddenError):
        archive_revision((OLD, NEW), OLD.version_id, OLD.tenant_id, can_edit=False, now=NOW)
    with pytest.raises(ForbiddenError):
        latest_active((OLD, NEW), uuid4())
