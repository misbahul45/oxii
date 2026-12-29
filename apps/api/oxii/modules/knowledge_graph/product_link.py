from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Product:
    tenant_id: UUID
    product_id: UUID
    active: bool


@dataclass(frozen=True, slots=True)
class Source:
    tenant_id: UUID
    document_version_id: UUID
    published_at: datetime
    content_digest: bytes
    published: bool
    readable: bool


@dataclass(frozen=True, slots=True)
class ProductLink:
    product_id: UUID
    source: Source


def link_product(
    tenant_id: UUID, product: Product, source: Source, *, can_edit: bool
) -> ProductLink:
    if (
        not can_edit
        or not source.readable
        or product.tenant_id != tenant_id
        or source.tenant_id != tenant_id
    ):
        raise ForbiddenError("Product link denied")
    if not product.active:
        raise ValueError("Product must be active")
    if not source.published:
        raise ValueError("Source must be published")
    if source.published_at.utcoffset() is None or len(source.content_digest) != 32:
        raise ValueError("Incomplete source provenance")
    return ProductLink(product.product_id, source)
