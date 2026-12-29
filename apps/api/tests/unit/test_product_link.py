from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge_graph.product_link import Product, Source, link_product

TENANT = uuid4()
PRODUCT = Product(TENANT, uuid4(), True)
SOURCE = Source(TENANT, uuid4(), datetime.now(UTC), bytes(32), True, True)


def test_link_preserves_version_provenance_and_stable_identity() -> None:
    link = link_product(TENANT, PRODUCT, SOURCE, can_edit=True)
    assert link.product_id == PRODUCT.product_id
    assert link.source == SOURCE
    assert link_product(TENANT, PRODUCT, SOURCE, can_edit=True) == link


def test_archived_or_incomplete_evidence_is_not_linkable() -> None:
    with pytest.raises(ValueError):
        link_product(TENANT, replace(PRODUCT, active=False), SOURCE, can_edit=True)
    for source in (replace(SOURCE, published=False), replace(SOURCE, content_digest=b"")):
        with pytest.raises(ValueError):
            link_product(TENANT, PRODUCT, source, can_edit=True)


def test_link_requires_editor_and_readable_tenant_endpoints() -> None:
    for product, source, allowed in (
        (PRODUCT, SOURCE, False),
        (PRODUCT, replace(SOURCE, readable=False), True),
        (PRODUCT, replace(SOURCE, tenant_id=uuid4()), True),
        (replace(PRODUCT, tenant_id=uuid4()), SOURCE, True),
    ):
        with pytest.raises(ForbiddenError):
            link_product(TENANT, product, source, can_edit=allowed)
