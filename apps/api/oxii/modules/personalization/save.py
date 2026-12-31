from typing import Any

from pydantic import Field

from oxii.modules.memory.confirm import presentation_hints
from oxii.modules.personalization.preferences import (
    default_preferences,
    validate_preferences,
)
from oxii.modules.workspace.operations import Command, Context, Data, WorkspaceInput


def serialize(ctx: Context, preferences: Any) -> Data:
    return {
        "user_id": str(ctx.actor.user_id),
        "workspace_slug": "",
        "card_order": list(preferences.card_order),
        "density": preferences.density,
        "version": preferences.version,
    }


async def current_preferences(ctx: Context) -> Data:
    record = await ctx.lookup("preference", ctx.actor.user_id)
    if record is None:
        result = serialize(ctx, default_preferences())
        if ctx.actor.role == "owner":
            hints = await presentation_hints(ctx)
            result["density"] = hints.get("density", result["density"])
        return result
    return record


class SavePreferences(Command):
    card_order: list[str] = Field(min_length=1)
    density: str

    async def apply(self, ctx: Context) -> Data:
        existing = await ctx.lookup("preference", ctx.actor.user_id)
        version = int(existing["version"]) + 1 if existing else 1
        preferences = validate_preferences(self.card_order, self.density, version)
        record = serialize(ctx, preferences)
        record["workspace_slug"] = self.workspace_slug
        await ctx.put("preference", ctx.actor.user_id, record)
        return record


class ResetPreferencesInput(WorkspaceInput):
    expected_version: int = Field(ge=1)


class ResetPreferences(ResetPreferencesInput, Command):
    async def validate_replay(self, ctx: Context, result: Data) -> None:
        record = await ctx.lookup("preference", ctx.actor.user_id)
        if record is None or record["version"] != result["version"]:
            raise ValueError("Preferences have changed since reset")

    async def apply(self, ctx: Context) -> Data:
        existing = await ctx.lookup("preference", ctx.actor.user_id)
        current_version = int(existing["version"]) if existing else 1
        if current_version != self.expected_version:
            raise ValueError("Refresh preferences before resetting")
        preferences = default_preferences(version=current_version + 1)
        record = serialize(ctx, preferences)
        record["workspace_slug"] = self.workspace_slug
        await ctx.put("preference", ctx.actor.user_id, record)
        return record
