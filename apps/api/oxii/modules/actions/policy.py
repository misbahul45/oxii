from uuid import UUID, uuid4

from pydantic import Field

from oxii.core.errors import ForbiddenError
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
        revisions = await ctx.find("policy_revision")
        version = max([self.expected_version, *(int(row["version"]) for row in revisions)]) + 1
        revision_id = uuid4()
        for row in revisions:
            if row.get("status") == "active" and str(row.get("revision_id")) != str(revision_id):
                await ctx.put(
                    "policy_revision",
                    UUID(str(row["revision_id"])),
                    {**row, "status": "superseded"},
                )
        await ctx.put(
            "policy_revision",
            revision_id,
            {
                "tenant_id": str(tenant),
                "revision_id": str(revision_id),
                "version": version,
                "threshold": self.threshold,
                "status": "active",
                "approved_by": str(ctx.actor.user_id),
                "approved_at": ctx.now.isoformat(),
            },
        )
        policy = {
            "status": "active",
            "version": version,
            "threshold": self.threshold,
            "revision_id": str(revision_id),
            "approved_by": str(ctx.actor.user_id),
            "approved_at": ctx.now.isoformat(),
        }
        await ctx.put("policy", tenant, policy)
        return await ctx.get("policy", tenant)


class ActivatePolicy(Command):
    policy_id: UUID
    expected_version: int = Field(ge=1)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        tenant = ctx.actor.tenant_id
        revision = await ctx.lookup("policy_revision", self.policy_id)
        if revision is None or revision.get("tenant_id") not in (None, str(tenant)):
            raise ForbiddenError()
        version = int(revision["version"])
        if version != self.expected_version:
            raise ValueError("Policy revision has changed")
        threshold = revision["threshold"]
        if type(threshold) is not int or threshold < 0:
            raise ValueError("Policy revision is not valid")
        current = await ctx.lookup("policy", tenant)
        if (
            revision.get("status") == "active"
            and current is not None
            and int(current["version"]) == version
            and str(current.get("revision_id")) == str(self.policy_id)
        ):
            return current
        for row in await ctx.find("policy_revision"):
            if str(row.get("revision_id")) != str(self.policy_id) and row.get("status") == "active":
                await ctx.put(
                    "policy_revision",
                    UUID(str(row["revision_id"])),
                    {**row, "status": "superseded"},
                )
        await ctx.put(
            "policy_revision",
            self.policy_id,
            {
                **revision,
                "status": "active",
                "activated_by": str(ctx.actor.user_id),
                "activated_at": ctx.now.isoformat(),
            },
        )
        policy = {
            "status": "active",
            "version": version,
            "threshold": threshold,
            "revision_id": str(self.policy_id),
            "approved_by": str(ctx.actor.user_id),
            "approved_at": ctx.now.isoformat(),
        }
        await ctx.put("policy", tenant, policy)
        return await ctx.get("policy", tenant)
