from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data


class SetPolicy(Command):
    threshold: int = Field(ge=0, lt=10**20, strict=True)
    expected_version: int = Field(ge=0)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        tenant = ctx.actor.tenant_id
        previous = await ctx.lookup("policy", tenant)
        if self.expected_version != (previous["version"] if previous else 0):
            raise ValueError("Policy has changed")
        policy = {
            "status": "active",
            "version": self.expected_version + 1,
            "threshold": self.threshold,
            "approved_by": str(ctx.actor.user_id),
            "approved_at": ctx.now.isoformat(),
        }
        await ctx.put("policy", tenant, policy)
        return await ctx.get("policy", tenant)
