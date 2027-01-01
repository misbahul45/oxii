from datetime import timedelta
from typing import Any, Literal, Self
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.approvals.reauth import consume_reauth_token
from oxii.modules.workspace.operations import Command, Context


class ApproveDecision(Command):
    action_id: UUID
    decision: Literal["approved", "rejected"] = "approved"
    rejection_reason: str | None = Field(default=None, min_length=1, max_length=1000)
    reviewed_sha256: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")
    expected_version: int
    reauth_token: str | None = Field(default=None, min_length=1, max_length=512)
    ttl_seconds: int = Field(default=3600, ge=1, le=86400)

    @model_validator(mode="after")
    def validate_reason(self) -> Self:
        if self.decision == "rejected" and not (self.rejection_reason or "").strip():
            raise ValueError("A rejection reason is required")
        if self.decision == "approved" and self.rejection_reason is not None:
            raise ValueError("An approval cannot include a rejection reason")
        return self

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("approver", "owner")
        record = await ctx.get("action_proposal", self.action_id)
        if self.expected_version < 1 or int(record["version"]) != self.expected_version:
            raise ValueError("Refresh the proposal before continuing")
        if record["status"] != "proposed":
            raise ValueError("Only proposed actions can be approved")
        if UUID(str(record["proposer_id"])) == ctx.actor.user_id:
            raise ForbiddenError("The proposer cannot approve their own action")
        digest = price_payload_digest(record)
        if record.get("payload_sha256") != digest or (
            self.reviewed_sha256 is not None and self.reviewed_sha256 != digest
        ):
            raise ForbiddenError("Proposal payload changed before approval")
        policy = await ctx.get("policy", ctx.actor.tenant_id)
        if policy["status"] != "active":
            raise ValueError("Active policy required")
        policy_version = str(policy["version"])
        if record["policy_version"] != policy_version:
            raise ValueError("Proposal requires a fresh policy review")
        high_risk = int(record["amount"]) >= int(policy["threshold"])
        if high_risk:
            ctx.require("owner")
        if self.reauth_token is not None:
            reauth = await consume_reauth_token(ctx, self.reauth_token)
        elif high_risk and self.decision == "approved":
            raise ForbiddenError("Reauthentication is required for high-risk approvals")
        else:
            reauth = {"reauth_token_id": None, "reauthenticated": False, "reauthenticated_at": None}
        decision_id = uuid4()
        expires_at = ctx.now + timedelta(seconds=self.ttl_seconds)
        decision = {
            "tenant_id": str(ctx.actor.tenant_id),
            "decision_id": str(decision_id),
            "proposal_id": str(self.action_id),
            "proposal_version": int(record["version"]),
            "policy_version": policy_version,
            "proposer_id": str(record["proposer_id"]),
            "actor_id": str(ctx.actor.user_id),
            "decision": self.decision,
            "rejection_reason": self.rejection_reason.strip() if self.rejection_reason else None,
            "payload_sha256": digest,
            "high_risk": high_risk,
            "reauthenticated": reauth["reauthenticated"],
            "reauth_token_id": reauth["reauth_token_id"],
            "reauthenticated_at": reauth["reauthenticated_at"],
            "expires_at": expires_at.isoformat(),
            "recorded_at": ctx.now.isoformat(),
        }
        await ctx.put("approval_decision", decision_id, decision)
        await ctx.put(
            "action_proposal",
            self.action_id,
            {
                **record,
                "status": self.decision,
                "rejection_reason": decision["rejection_reason"],
                "decision_id": str(decision_id),
                f"{self.decision}_by": str(ctx.actor.user_id),
                f"{self.decision}_at": ctx.now.isoformat(),
            },
        )
        return {
            "decision_id": str(decision_id),
            "action_id": str(self.action_id),
            "status": self.decision,
            "proposal_version": int(record["version"]),
            "policy_version": policy_version,
            "high_risk": high_risk,
            "reauthenticated": reauth["reauthenticated"],
            "approver_id": str(ctx.actor.user_id),
            "expires_at": expires_at.isoformat(),
        }
