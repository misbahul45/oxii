from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Candidate:
    tenant_id: UUID
    product_id: UUID
    sku: str
    document_version_id: UUID
    accessible: bool


def confirm_product(
    tenant_id: UUID, candidates: Sequence[Candidate], selected_id: UUID | None, *, can_edit: bool
) -> Candidate:
    if not can_edit or any(c.tenant_id != tenant_id or not c.accessible for c in candidates):
        raise ForbiddenError("Candidate access denied")
    selected = [c for c in candidates if c.product_id == selected_id]
    if len(selected) != 1:
        raise ValueError("Select exactly one product")
    sku = selected[0].sku.strip()
    if not sku or sum(c.sku.strip() == sku for c in candidates) != 1:
        raise ValueError("Provide a distinct product SKU")
    return selected[0]
