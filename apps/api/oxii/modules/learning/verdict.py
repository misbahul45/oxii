from typing import Literal
from uuid import UUID

from oxii.modules.learning.draft import current_evaluation
from oxii.modules.learning.review import ReviewInput, review_hypothesis
from oxii.modules.workspace.operations import BusinessCommand, Context, Data, WorkspaceInput


class ReviewHypothesisInput(WorkspaceInput):
    decision: Literal["accept", "reject"]


class ReviewHypothesis(ReviewHypothesisInput, BusinessCommand):
    legacy_role = "analyst"
    hypothesis_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx.require("analyst", "owner")
        row = await ctx.get("hypothesis", self.hypothesis_id)
        if row["status"] != "proposed":
            raise ValueError("Hypothesis already reviewed")
        outcome = await current_evaluation(ctx, UUID(row["outcome_id"]))
        policy = await ctx.get("policy", ctx.actor.tenant_id)
        item = ReviewInput(
            ctx.actor.tenant_id,
            self.hypothesis_id,
            outcome.outcome_id,
            row["source_version"],
            row["policy_version"],
            outcome.status == "completed" and outcome.source_version == row["source_version"],
            policy["status"] == "active" and bool(policy["approved_by"]),
        )
        review = review_hypothesis(item, ctx.actor, str(policy["version"]), self.decision, ctx.now)
        row.update(
            status="reviewed",
            reviewer_id=str(review.reviewer_id),
            decision=review.decision,
            reviewed_at=review.reviewed_at.isoformat(),
        )
        await ctx.put("hypothesis_review", self.hypothesis_id, row.copy())
        await ctx.put("hypothesis", self.hypothesis_id, row)
        return await ctx.get("hypothesis", self.hypothesis_id)
