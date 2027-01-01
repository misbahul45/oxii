from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data, WorkspaceInput


class DraftCampaign(Command):
    name: str = Field(min_length=1, max_length=200)
    objective: str = Field(min_length=1, max_length=500)
    target_audience: str = Field(min_length=1, max_length=500)
    budget_cap: int = Field(ge=0, lt=10**15)
    cost: int = Field(ge=0, lt=10**15)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        if self.cost > self.budget_cap:
            raise ValueError("Cost exceeds the campaign budget cap")
        campaign_id = uuid4()
        await ctx.put(
            "campaign",
            campaign_id,
            {
                "campaign_id": str(campaign_id),
                "name": self.name.strip(),
                "objective": self.objective.strip(),
                "target_audience": self.target_audience.strip(),
                "budget_cap": self.budget_cap,
                "cost": self.cost,
                "status": "draft",
                "version": 1,
                "actor_id": str(ctx.actor.user_id),
                "created_at": ctx.now.isoformat(),
            },
        )
        return {
            "campaign_id": str(campaign_id),
            "status": "draft",
            "version": 1,
            "name": self.name.strip(),
            "target_audience": self.target_audience.strip(),
            "budget_cap": self.budget_cap,
            "cost": self.cost,
            "remaining": self.budget_cap - self.cost,
            "sent": False,
        }


class ApproveCampaignInput(WorkspaceInput):
    expected_version: int = Field(ge=1)
    content_reviewed: bool


class ApproveCampaign(Command):
    campaign_id: UUID
    expected_version: int = Field(ge=1)
    content_reviewed: bool

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        record = await ctx.get("campaign", self.campaign_id)
        if record.get("status") != "draft":
            raise ValueError("Only draft campaigns can be approved")
        if int(record["version"]) != self.expected_version:
            raise ValueError("Campaign has changed; reload and retry")
        if not self.content_reviewed:
            raise ValueError("Campaign content has not been reviewed")
        if int(record["cost"]) > int(record["budget_cap"]):
            raise ValueError("Campaign budget cap exceeded")
        version = int(record["version"]) + 1
        scheduled_at = ctx.now.isoformat()
        await ctx.put(
            "campaign",
            self.campaign_id,
            {
                **record,
                "status": "approved",
                "version": version,
                "scheduled_at": scheduled_at,
                "approved_by": str(ctx.actor.user_id),
                "updated_at": scheduled_at,
            },
        )
        return {
            "campaign_id": str(self.campaign_id),
            "status": "approved",
            "version": version,
            "scheduled": True,
            "scheduled_at": scheduled_at,
        }
