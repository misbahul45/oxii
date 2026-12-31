from dataclasses import replace
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.retrieval import RankedRevision, fuse_revisions


def test_fusion_rewards_independent_matches_and_ignores_duplicate_chunks():
    tenant = uuid4()
    first, shared, third = (RankedRevision(tenant, uuid4()) for _ in range(3))
    assert fuse_revisions(tenant, [first, first, shared], [third, shared], limit=1) == [
        shared.version_id
    ]
    assert fuse_revisions(tenant, [], [], limit=1) == []


def test_fusion_rejects_foreign_revisions_even_outside_top_k():
    tenant = uuid4()
    item = RankedRevision(tenant, uuid4())
    with pytest.raises(ForbiddenError):
        fuse_revisions(tenant, [item], [item, replace(item, tenant_id=uuid4())], limit=1)
    with pytest.raises(ValueError):
        fuse_revisions(tenant, [item], [], limit=21)
