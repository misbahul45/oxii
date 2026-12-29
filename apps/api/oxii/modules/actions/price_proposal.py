from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class WorkspaceGrant:
    tenant_id: UUID
    actor_id: UUID
    workspace_slug: str
    membership_role: str
    membership_status: str


@dataclass(frozen=True, slots=True)
class ProductPrice:
    tenant_id: UUID
    product_id: UUID
    amount: int
    version: int
    active: bool


@dataclass(frozen=True, slots=True)
class PriceProposal:
    actor_id: UUID
    original: ProductPrice
    amount: int
    reason: str
    version: int = field(default=1, init=False)
    status: Literal["proposed"] = field(default="proposed", init=False)


def propose_price(
    grant: WorkspaceGrant, price: ProductPrice, *, amount: int, reason: str, expected_version: int
) -> PriceProposal:
    if (
        grant.tenant_id != price.tenant_id
        or not grant.workspace_slug.strip()
        or grant.membership_status != "active"
        or grant.membership_role not in {"owner", "manager"}
    ):
        raise ForbiddenError("Price proposal denied")
    if not price.active or price.version < 1 or price.version != expected_version:
        raise ValueError("Refresh the product price before proposing a change")
    if not 0 <= amount < 10**20 or not reason.strip():
        raise ValueError("A valid price and reason are required")
    return PriceProposal(grant.actor_id, price, amount, reason.strip())
