from datetime import datetime
from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.learning.hypothesis import Evaluation, draft_hypothesis
from oxii.modules.workspace.operations import BusinessCommand, Context, Data


async def current_evaluation(ctx: Context, outcome_id: UUID) -> Evaluation:
    row = await ctx.get("outcome", outcome_id)
    metric = await ctx.get("metric_snapshots", UUID(row["metric_id"]))
    if row["source_version"] != metric["source_version"]:
        raise ValueError("Refresh the evaluation before review")
    return Evaluation(
        ctx.actor.tenant_id,
        outcome_id,
        UUID(row["proposal_id"]),
        UUID(row["metric_id"]),
        datetime.fromisoformat(row["observed_at"]),
        row["source_version"],
        row["status"],
    )


class DraftHypothesis(BusinessCommand):
    legacy_role = "analyst"
    outcome_id: UUID
    expected_version: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=2000)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("analyst", "owner")
        evaluation = await current_evaluation(ctx, self.outcome_id)
        draft = draft_hypothesis(evaluation, ctx.actor, self.text, self.expected_version)
        policy = await ctx.get("policy", ctx.actor.tenant_id)
        key = uuid4()
        row = {
            "hypothesis_id": str(key),
            "outcome_id": str(self.outcome_id),
            "source_version": evaluation.source_version,
            "metric_id": str(evaluation.metric_id),
            "proposal_id": str(evaluation.proposal_id),
            "observed_at": evaluation.observed_at.isoformat(),
            "activation": "inactive",
            "author_id": str(draft.analyst_id),
            "text": draft.text,
            "status": "proposed",
            "policy_version": str(policy["version"]),
        }
        await ctx.put("hypothesis", key, row)
        return await ctx.get("hypothesis", key)
