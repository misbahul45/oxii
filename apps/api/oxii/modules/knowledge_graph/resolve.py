from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from oxii.modules.knowledge.publish import active_source
from oxii.modules.knowledge_graph.disambiguation import Candidate, confirm_product
from oxii.modules.workspace.operations import BusinessCommand, Context


class Resolve(BusinessCommand):
    legacy_role = "editor"
    version_id: UUID
    candidate_ids: list[UUID]
    selected_id: UUID

    async def validate_replay(self, ctx: Context, result: dict[str, Any]) -> None:
        await active_source(ctx, self.version_id)
        await ctx.get("product", UUID(result["product_id"]))
        if await ctx.find("archived_product", product_id=result["product_id"]):
            raise ValueError("Product no longer available")

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("editor", "owner")
        tenant_id = ctx.actor.tenant_id
        candidates: list[Candidate] = []
        for product_id in self.candidate_ids:
            record = await ctx.get("product", product_id)
            archived = await ctx.find("archived_product", product_id=str(product_id))
            candidates.append(
                Candidate(
                    tenant_id=tenant_id,
                    product_id=product_id,
                    sku=str(record.get("sku", "")),
                    document_version_id=self.version_id,
                    accessible=not archived,
                )
            )
        selected = confirm_product(tenant_id, candidates, self.selected_id, can_edit=True)
        source = await active_source(ctx, self.version_id)
        published_at = datetime.fromisoformat(str(source["published_at"]))
        digest = str(source["digest"])
        if published_at.utcoffset() is None or len(bytes.fromhex(digest)) != 32:
            raise ValueError("Incomplete source provenance")
        link_id = uuid4()
        await ctx.put(
            "knowledge_relationship",
            link_id,
            {
                "id": str(link_id),
                "resolved_by": str(ctx.actor.user_id),
                "resolved_at": ctx.now.isoformat(),
                "candidates": [str(key) for key in self.candidate_ids],
                "product_id": str(selected.product_id),
                "version_id": str(self.version_id),
                "document_id": str(source["document_id"]),
                "digest": digest,
                "published_at": str(source["published_at"]),
            },
        )
        return {
            "id": str(link_id),
            "workspace_slug": self.workspace_slug,
            "product_id": str(selected.product_id),
            "version_id": str(self.version_id),
            "document_id": str(source["document_id"]),
            "digest": digest,
            "status": "resolved",
        }
