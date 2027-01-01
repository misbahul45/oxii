from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data


def aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


class PlanStrategy(Command):
    baseline_margin: float = Field(ge=0, le=100)
    target_margin: float = Field(ge=0, le=100)
    deadline: datetime

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        deadline = aware(self.deadline)
        if deadline <= ctx.now:
            raise ValueError("Deadline has passed; refresh the plan inputs")
        plan_id = uuid4()
        margin_delta = self.target_margin - self.baseline_margin
        await ctx.put(
            "strategy_plan",
            plan_id,
            {
                "plan_id": str(plan_id),
                "status": "planned",
                "baseline_margin": self.baseline_margin,
                "target_margin": self.target_margin,
                "margin_delta": margin_delta,
                "deadline": deadline.isoformat(),
                "version": 1,
                "actor_id": str(ctx.actor.user_id),
                "created_at": ctx.now.isoformat(),
            },
        )
        return {
            "plan_id": str(plan_id),
            "status": "planned",
            "version": 1,
            "baseline_margin": self.baseline_margin,
            "target_margin": self.target_margin,
            "margin_delta": margin_delta,
            "deadline": deadline.isoformat(),
        }


class ReviewStrategyProgress(Command):
    strategy_id: UUID
    expected_version: int = Field(ge=1)
    observed_margin: float = Field(ge=0, le=100)
    period_start: datetime | None = None
    period_end: datetime | None = None

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        plan = await ctx.get("strategy_plan", self.strategy_id)
        if int(plan["version"]) != self.expected_version:
            raise ValueError("Strategy has changed; reload and retry")
        baseline = plan.get("baseline_margin")
        target = plan.get("target_margin")
        if baseline is None or target is None:
            raise ValueError("Baseline and target are required for a progress review")
        if self.period_start is None or self.period_end is None:
            raise ValueError("Measurement period is required for a progress review")
        start = aware(self.period_start)
        end = aware(self.period_end)
        if end <= start:
            raise ValueError("Measurement period end must be after its start")
        if float(target) == float(baseline):
            raise ValueError("Target must differ from baseline to compute progress")
        progress = (self.observed_margin - float(baseline)) / (float(target) - float(baseline))
        version = int(plan["version"]) + 1
        review_id = uuid4()
        await ctx.put(
            "strategy_review",
            review_id,
            {
                "review_id": str(review_id),
                "strategy_id": str(self.strategy_id),
                "period_start": start.isoformat(),
                "period_end": end.isoformat(),
                "observed_margin": self.observed_margin,
                "baseline_margin": baseline,
                "target_margin": target,
                "progress": progress,
                "version": version,
                "actor_id": str(ctx.actor.user_id),
                "created_at": ctx.now.isoformat(),
            },
        )
        await ctx.put(
            "strategy_plan",
            self.strategy_id,
            {
                **plan,
                "version": version,
                "last_review_id": str(review_id),
                "updated_at": ctx.now.isoformat(),
            },
        )
        return {
            "review_id": str(review_id),
            "strategy_id": str(self.strategy_id),
            "status": "reviewed",
            "version": version,
            "progress": progress,
            "observed_margin": self.observed_margin,
            "period_start": start.isoformat(),
            "period_end": end.isoformat(),
        }
