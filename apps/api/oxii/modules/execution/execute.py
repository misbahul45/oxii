from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.execution.approval_gate import Approval, Proposal, require_approval
from oxii.modules.workspace.operations import BusinessCommand, Context


class Execute(BusinessCommand):
    legacy_role = "operator"
    action_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("operator", "owner")
        record = await ctx.get("action_proposal", self.action_id)
        if record["status"] != "approved":
            raise ValueError("Only approved actions can be executed")
        proposal = Proposal(
            tenant_id=UUID(str(record["tenant_id"])),
            proposal_id=self.action_id,
            proposal_version=int(record["version"]),
            policy_version=str(record["policy_version"]),
            proposer_id=UUID(str(record["proposer_id"])),
        )
        policy = await ctx.get("policy", ctx.actor.tenant_id)
        if policy["status"] != "active" or str(policy["version"]) != proposal.policy_version:
            raise ForbiddenError("Approval policy has changed")
        bound_id = UUID(record["decision_id"])
        row = await ctx.get("approval_decision", bound_id)
        digest = price_payload_digest(record)
        if record.get("payload_sha256") != digest or row.get("payload_sha256") != digest:
            raise ForbiddenError("Approval does not match the current proposal payload")
        approval = Approval(
            decision_id=UUID(str(row["decision_id"])),
            tenant_id=UUID(str(row["tenant_id"])),
            proposal=Proposal(
                tenant_id=UUID(str(row["tenant_id"])),
                proposal_id=UUID(str(row["proposal_id"])),
                proposal_version=int(row["proposal_version"]),
                policy_version=str(row["policy_version"]),
                proposer_id=UUID(str(row["proposer_id"])),
            ),
            actor_id=UUID(str(row["actor_id"])),
            decision=str(row["decision"]),
            expires_at=datetime.fromisoformat(str(row["expires_at"])),
        )
        decision_id = require_approval(proposal, approval, now=ctx.now)
        if decision_id != bound_id:
            raise ForbiddenError("Approval identity mismatch")
        return await self._apply_price(ctx, record, proposal, decision_id)

    async def _apply_price(
        self, ctx: Context, record: dict[str, Any], proposal: Proposal, decision_id: UUID
    ) -> dict[str, Any]:
        product_id = UUID(str(record["product_id"]))
        price_row = await ctx.get("product_price", product_id)
        if (
            not price_row["active"]
            or price_row["amount"] != record["original_amount"]
            or price_row["version"] != record["original_version"]
        ):
            raise ValueError("Product price has changed")
        await ctx.put(
            "product_price",
            product_id,
            {
                **price_row,
                "amount": int(record["amount"]),
                "version": int(price_row["version"]) + 1,
                "updated_at": ctx.now.isoformat(),
            },
        )
        execution_id = uuid4()
        step = {
            "step_id": str(uuid4()),
            "name": "apply_price_change",
            "status": "completed",
            "attempts": 1,
            "max_attempts": 3,
            "lease_until": None,
        }
        verification = {**step, "step_id": str(uuid4()), "name": "verify_price"}
        price_version = int(price_row["version"]) + 1
        try:
            await ctx.verify_price(product_id, int(record["amount"]), price_version)
        except TimeoutError:
            verification.update(status="failed", failure_class="transient")
        status = verification["status"]
        execution = {
            "tenant_id": str(ctx.actor.tenant_id),
            "execution_id": str(execution_id),
            "workspace_slug": self.workspace_slug,
            "action_id": str(self.action_id),
            "proposal_version": proposal.proposal_version,
            "decision_id": str(decision_id),
            "policy_version": proposal.policy_version,
            "actor_id": str(ctx.actor.user_id),
            "status": status,
            "price_version": price_version,
            "result": {
                "kind": str(record["kind"]),
                "product_id": str(product_id),
                "from_amount": int(record["original_amount"]),
                "to_amount": int(record["amount"]),
                "reason": str(record["reason"]),
            },
            "steps": [step, verification],
            "created_at": ctx.now.isoformat(),
            "completed_at": ctx.now.isoformat() if status == "completed" else None,
            "updated_at": ctx.now.isoformat(),
        }
        await ctx.put("execution", execution_id, execution)
        await ctx.put(
            "action_proposal",
            self.action_id,
            {**record, "status": "executed", "execution_id": str(execution_id)},
        )
        return {
            "execution_id": str(execution_id),
            "action_id": str(self.action_id),
            "status": status,
            "decision_id": str(decision_id),
            "policy_version": proposal.policy_version,
            "result": execution["result"],
            "steps": execution["steps"],
        }
