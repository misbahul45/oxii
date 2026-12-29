from dataclasses import replace
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge_graph.disambiguation import Candidate, confirm_product

A = Candidate(uuid4(), uuid4(), "SKU-A", uuid4(), True)
B = replace(A, product_id=uuid4(), sku="SKU-B")


def test_only_explicit_distinguishable_choice_is_accepted() -> None:
    assert confirm_product(A.tenant_id, [A, B], B.product_id, can_edit=True) == B
    for chosen in (None, uuid4()):
        with pytest.raises(ValueError):
            confirm_product(A.tenant_id, [A, B], chosen, can_edit=True)
    with pytest.raises(ValueError):
        confirm_product(A.tenant_id, [A, replace(B, sku=" SKU-A ")], A.product_id, can_edit=True)


def test_inaccessible_candidates_fail_closed() -> None:
    for invalid in (replace(A, tenant_id=uuid4()), replace(A, accessible=False)):
        with pytest.raises(ForbiddenError):
            confirm_product(A.tenant_id, [invalid, B], B.product_id, can_edit=True)


def test_read_access_does_not_authorize_confirmation() -> None:
    with pytest.raises(ForbiddenError):
        confirm_product(A.tenant_id, [A, B], B.product_id, can_edit=False)
