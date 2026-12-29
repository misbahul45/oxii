from dataclasses import replace
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.attribution import Fact, attribute_answer

FACT = Fact(uuid4(), uuid4(), "currency", "IDR", True)


def test_consensus_retains_unique_sources_and_limits() -> None:
    second = replace(FACT, document_version_id=uuid4())
    answer = attribute_answer(FACT.tenant_id, "currency", [FACT, FACT, second])
    assert answer.value == "IDR"
    assert answer.sources == (FACT.document_version_id, second.document_version_id)
    assert answer.limit == "supplied_sources_only"


def test_no_answer_on_missing_conflicting_or_inaccessible_evidence() -> None:
    for facts in ([], [FACT, replace(FACT, value="USD")], [replace(FACT, subject="price")]):
        with pytest.raises(ValueError):
            attribute_answer(FACT.tenant_id, "currency", facts)
    for denied in (replace(FACT, tenant_id=uuid4()), replace(FACT, accessible=False)):
        with pytest.raises(ForbiddenError):
            attribute_answer(FACT.tenant_id, "currency", [FACT, denied])
