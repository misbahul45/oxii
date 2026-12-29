from dataclasses import replace
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.price_proposal import ProductPrice, WorkspaceGrant, propose_price

GRANT = WorkspaceGrant(uuid4(), uuid4(), "shop", "manager", "active")
PRICE = ProductPrice(GRANT.tenant_id, uuid4(), 18000, 2, True)


def test_proposal_waits_for_decision_and_keeps_existing_price() -> None:
    proposal = propose_price(GRANT, PRICE, amount=15000, reason=" Promo ", expected_version=2)
    assert proposal.status == "proposed"
    assert proposal.reason == "Promo"
    assert proposal.original == PRICE
    assert proposal.amount == 15000
    assert PRICE.amount == 18000
    assert proposal.version == 1
    assert proposal.actor_id == GRANT.actor_id


def test_reject_invalid_price_reason_or_stale_target() -> None:
    for amount, reason, version in ((-1, "Promo", 2), (0, " ", 2), (10, "Promo", 1)):
        with pytest.raises(ValueError):
            propose_price(GRANT, PRICE, amount=amount, reason=reason, expected_version=version)
    with pytest.raises(ValueError):
        propose_price(GRANT, replace(PRICE, active=False), amount=1, reason="X", expected_version=2)


@pytest.mark.parametrize(
    "grant",
    [
        replace(GRANT, tenant_id=uuid4()),
        replace(GRANT, membership_status="revoked"),
        replace(GRANT, membership_role="viewer"),
        replace(GRANT, workspace_slug=""),
    ],
)
def test_denied_workspace_cannot_propose(grant: WorkspaceGrant) -> None:
    with pytest.raises(ForbiddenError):
        propose_price(grant, PRICE, amount=1, reason="Promo", expected_version=2)
