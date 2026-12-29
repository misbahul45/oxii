from typing import Any
from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.actions.price_proposal import ProductPrice, WorkspaceGrant, propose_price
from oxii.modules.workspace.operations import Command, Context


class Propose(Command):
    product_id: UUID
    amount: int = Field(strict=True)
    reason: str
    expected_version: int

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("manager")
        grant = WorkspaceGrant(
            ctx.actor.tenant_id, ctx.actor.user_id, self.workspace_slug, ctx.actor.role, "active"
        )
        price_row = await ctx.get("product_price", self.product_id)
        price = ProductPrice(
            tenant_id=UUID(str(price_row.get("tenant_id") or ctx.actor.tenant_id)),
            product_id=self.product_id,
            amount=int(price_row["amount"]),
            version=int(price_row["version"]),
            active=bool(price_row["active"]),
        )
        proposal = propose_price(
            grant,
            price,
            amount=self.amount,
            reason=self.reason,
            expected_version=self.expected_version,
        )
        policy = await ctx.get("policy", ctx.actor.tenant_id)
        if policy["status"] != "active":
            raise ValueError("Active policy required")
        policy_version = str(policy["version"])
        action_id = uuid4()
        record = {
            "tenant_id": str(ctx.actor.tenant_id),
            "workspace_slug": self.workspace_slug,
            "kind": "price_change",
            "product_id": str(self.product_id),
            "amount": proposal.amount,
            "reason": proposal.reason,
            "proposer_id": str(proposal.actor_id),
            "original_amount": price.amount,
            "original_version": price.version,
            "status": proposal.status,
            "version": proposal.version,
            "policy_version": policy_version,
            "actor_id": None,
            "cancel_reason": None,
            "recorded_at": None,
            "created_at": ctx.now.isoformat(),
        }
        await ctx.put("action_proposal", action_id, record)
        return {
            "action_id": str(action_id),
            "workspace_slug": self.workspace_slug,
            "status": proposal.status,
            "version": proposal.version,
            "amount": proposal.amount,
            "reason": proposal.reason,
            "policy_version": policy_version,
            "created_at": record["created_at"],
        }
