from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from oxii.modules.knowledge.publish import active_source
from oxii.modules.knowledge_graph.product_link import Product, Source, link_product
from oxii.modules.workspace.operations import BusinessCommand, Context


class Link(BusinessCommand):
    legacy_role = "editor"
    product_id: UUID
    version_id: UUID

    async def validate_replay(self, ctx: Context, result: dict[str, Any]) -> None:
        await active_source(ctx, self.version_id)
        await ctx.get("product", UUID(result["product_id"]))
        if await ctx.find("archived_product", product_id=result["product_id"]):
            raise ValueError("Product no longer available")

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("editor", "owner")
        tenant_id = ctx.actor.tenant_id
        await ctx.get("product", self.product_id)
        archived = await ctx.find("archived_product", product_id=str(self.product_id))
        source = await active_source(ctx, self.version_id)
        provenance = Source(
            tenant_id=tenant_id,
            document_version_id=UUID(str(source["version_id"])),
            published_at=datetime.fromisoformat(str(source["published_at"])),
            content_digest=bytes.fromhex(str(source["digest"])),
            published=True,
            readable=True,
        )
        linked = link_product(
            tenant_id,
            Product(tenant_id=tenant_id, product_id=self.product_id, active=not archived),
            provenance,
            can_edit=True,
        )
        link_id = uuid4()
        await ctx.put(
            "knowledge_relationship",
            link_id,
            {
                "id": str(link_id),
                "linked_by": str(ctx.actor.user_id),
                "linked_at": ctx.now.isoformat(),
                "product_id": str(linked.product_id),
                "version_id": str(self.version_id),
                "document_id": str(source["document_id"]),
                "digest": str(source["digest"]),
                "published_at": str(source["published_at"]),
            },
        )
        return {
            "id": str(link_id),
            "workspace_slug": self.workspace_slug,
            "product_id": str(linked.product_id),
            "version_id": str(self.version_id),
            "document_id": str(source["document_id"]),
            "digest": str(source["digest"]),
            "status": "verified",
        }
