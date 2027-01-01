from uuid import UUID, uuid4

from pydantic import Field, field_validator
from sqlalchemy import func, select

from oxii.core.errors import ForbiddenError
from oxii.modules.notice_delivery import Category, preferences
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Command, Context, Data


async def inbox(ctx: Context) -> Data:
    ctx.require("owner")
    payload = WorkspaceRecord.payload
    scope = (
        WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
        WorkspaceRecord.kind == "notification",
        payload["owner_id"].astext == str(ctx.actor.user_id),
    )
    unread = payload["status"].astext == "unread"
    count = await ctx.db.scalar(
        select(func.count()).select_from(WorkspaceRecord).where(*scope, unread)
    )
    rows = await ctx.db.scalars(
        select(payload)
        .where(*scope)
        .order_by(unread.desc(), payload["created_at"].astext.desc(), WorkspaceRecord.id)
        .limit(50)
    )
    return {
        **await preferences(ctx),
        "unread": count,
        "items": [{k: v for k, v in row.items() if k != "owner_id"} for row in rows],
    }


async def record(ctx: Context, event: str, key: UUID, version: int) -> None:
    await ctx.put(
        "notification_event",
        uuid4(),
        {
            "event": event,
            "resource_id": str(key),
            "version": version,
            "actor_id": str(ctx.actor.user_id),
            "at": ctx.now.isoformat(),
        },
    )


class ReadNotice(Command):
    notice_id: UUID
    version: int = Field(ge=1, strict=True)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        item = await ctx.get("notification", self.notice_id)
        if item["owner_id"] != str(ctx.actor.user_id):
            raise ForbiddenError()
        if item["version"] != self.version:
            raise ValueError("Notification changed")
        if item["status"] == "unread":
            item = {**item, "status": "read", "version": self.version + 1}
            await ctx.put("notification", self.notice_id, item)
            await record(ctx, "notifications.read.v1", self.notice_id, item["version"])
        return {"status": "read", "version": item["version"]}


class SetNoticePreferences(Command):
    categories: list[Category] = Field(max_length=3)
    version: int = Field(ge=0, strict=True)

    @field_validator("categories")
    @classmethod
    def distinct(cls, values: list[Category]) -> list[Category]:
        if len(set(values)) != len(values):
            raise ValueError("Duplicate category")
        return values

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        if (await preferences(ctx))["version"] != self.version:
            raise ValueError("Preferences changed")
        await ctx.put(
            "notice_preferences",
            ctx.actor.user_id,
            {"categories": self.categories, "version": self.version + 1},
        )
        await record(
            ctx, "notification.preferences_updated.v1", ctx.actor.user_id, self.version + 1
        )
        return await preferences(ctx)
