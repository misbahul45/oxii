from datetime import date, datetime, time
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from pydantic import Field

from oxii.modules.workspace.operations import BusinessCommand, Context, Data


class Evaluate(BusinessCommand):
    legacy_role = "analyst"
    execution_id: UUID
    metric_id: UUID
    target: int = Field(ge=0, strict=True)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("analyst", "owner")
        execution = await ctx.get("execution", self.execution_id)
        metric = await ctx.get("metric_snapshots", self.metric_id)
        if execution["status"] != "completed":
            raise ValueError("Execution is incomplete")
        zone = ZoneInfo(metric["timezone"])
        start = datetime.combine(date.fromisoformat(metric["period_start"]), time.min, zone)
        end = datetime.combine(date.fromisoformat(metric["period_end"]), time.min, zone)
        if not datetime.fromisoformat(execution["completed_at"]) <= start < end <= ctx.now:
            raise ValueError("A closed observation window after execution is required")
        outcome_id = uuid4()
        outcome = {
            "outcome_id": str(outcome_id),
            "execution_id": str(self.execution_id),
            "proposal_id": execution["action_id"],
            "metric_id": str(self.metric_id),
            "start": start.isoformat(),
            "end": end.isoformat(),
            "target": self.target,
            "delta": metric["value"] - self.target,
            "observed_at": ctx.now.isoformat(),
            "source_version": metric["source_version"],
            "status": "completed",
        }
        await ctx.put("outcome", outcome_id, outcome)
        return await ctx.get("outcome", outcome_id)
