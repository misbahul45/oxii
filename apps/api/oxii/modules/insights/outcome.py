from datetime import datetime
from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data


class RecordOutcomeFeedback(Command):
    outcome_id: UUID
    feedback: str = Field(min_length=1, max_length=2000)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        outcome = await ctx.get("outcome", self.outcome_id)
        if outcome.get("status") != "completed":
            raise ValueError("Outcome is not verified")
        if datetime.fromisoformat(outcome["end"]) > ctx.now:
            raise ValueError("Measurement window is still open")
        feedback_id = uuid4()
        record: Data = {
            "feedback_id": str(feedback_id),
            "outcome_id": str(self.outcome_id),
            "execution_id": outcome["execution_id"],
            "proposal_id": outcome.get("proposal_id"),
            "window": {"start": outcome["start"], "end": outcome["end"]},
            "feedback": self.feedback,
            "status": "recorded",
            "recorded_at": ctx.now.isoformat(),
        }
        await ctx.put("outcome_feedback", feedback_id, record)
        return record
