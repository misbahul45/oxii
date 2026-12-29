from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.citations import Evidence, cite_return_policy

TEXT = "Lampirkan nomor pesanan."
SOURCE = Evidence(
    uuid4(),
    uuid4(),
    uuid4(),
    datetime.now(UTC),
    sha256(TEXT.encode()).digest(),
    TEXT,
    authorized=True,
    published=True,
)


def test_quote_comes_from_current_authorized_document() -> None:
    answer = cite_return_policy(SOURCE, tenant_id=SOURCE.tenant_id, current=SOURCE)
    assert answer.quote == TEXT
    assert answer.document_id == SOURCE.document_id
    assert answer.document_version_id == SOURCE.document_version_id


@pytest.mark.parametrize(
    "current",
    [
        None,
        replace(SOURCE, document_id=uuid4()),
        replace(SOURCE, document_version_id=uuid4()),
        replace(SOURCE, content="Isi berubah"),
        replace(SOURCE, published=False),
    ],
)
def test_recheck_rejects_changed_or_revoked_source(current: Evidence | None) -> None:
    with pytest.raises(ValueError):
        cite_return_policy(SOURCE, tenant_id=SOURCE.tenant_id, current=current)


def test_recheck_denies_foreign_tenant_or_revoked_permission() -> None:
    for denied in (replace(SOURCE, tenant_id=uuid4()), replace(SOURCE, authorized=False)):
        with pytest.raises(ForbiddenError):
            cite_return_policy(SOURCE, tenant_id=SOURCE.tenant_id, current=denied)
        with pytest.raises(ForbiddenError):
            cite_return_policy(denied, tenant_id=SOURCE.tenant_id, current=denied)


def test_matching_snapshots_are_not_proof_of_integrity() -> None:
    for bad in (
        replace(SOURCE, published_at=datetime(2026, 1, 1)),
        replace(SOURCE, content_digest=b"invalid"),
        replace(SOURCE, content=" ", content_digest=sha256(b" ").digest()),
    ):
        with pytest.raises(ValueError):
            cite_return_policy(bad, tenant_id=SOURCE.tenant_id, current=bad)
