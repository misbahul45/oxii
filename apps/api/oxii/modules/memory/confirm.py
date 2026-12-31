from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from oxii.modules.knowledge.publish import active_source
from oxii.modules.memory.confirmation import PreferenceEvidence, confirm_preference
from oxii.modules.workspace.operations import Command, Context


async def active_preferences(ctx: Context) -> list[dict[str, Any]]:
    ctx.require("owner")
    records = await ctx.find("memory", owner_id=str(ctx.actor.user_id))
    active = []
    for record in records:
        if record["revoked_at"]:
            continue
        version_id = UUID(record["version_id"])
        document = await ctx.get("document", UUID(record["document_id"]))
        if document["version_id"] != str(version_id):
            continue
        source = await active_source(ctx, version_id)
        if record["digest"] == source["digest"] and record["preference"] == source["content"]:
            active.append(record)
    return active


async def presentation_hints(ctx: Context) -> dict[str, str]:
    active = await active_preferences(ctx)
    hints: dict[str, str] = {}
    choices = {
        "currency": {"IDR", "USD"},
        "density": {"compact", "comfortable"},
    }
    for name, allowed in choices.items():
        selected = {item["preference"] for item in active if item["preference"] in allowed}
        if len(selected) == 1:
            hints[name] = selected.pop()
    return hints


class Confirm(Command):
    preference: str
    version_id: UUID

    async def validate_replay(self, ctx: Context, result: dict[str, Any]) -> None:
        await active_source(ctx, self.version_id)
        memory = await ctx.get("memory", UUID(result["id"]))
        if memory["revoked_at"] or memory["owner_id"] != str(ctx.actor.user_id):
            raise ValueError("Preference no longer available")

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("owner")
        tenant_id = ctx.actor.tenant_id
        owner_id = ctx.actor.user_id
        source = await active_source(ctx, self.version_id)
        evidence = PreferenceEvidence(
            tenant_id=tenant_id,
            owner_id=owner_id,
            document_version_id=UUID(str(source["version_id"])),
            published_at=datetime.fromisoformat(str(source["published_at"])),
            content_digest=bytes.fromhex(str(source["digest"])),
            supported_value=str(source["content"]),
            available=True,
        )
        confirmed = confirm_preference(
            tenant_id, owner_id, self.preference, evidence, confirmed=True
        )
        memory_id = uuid4()
        await ctx.put(
            "memory",
            memory_id,
            {
                "id": str(memory_id),
                "owner_id": str(owner_id),
                "preference": confirmed.preference,
                "version_id": str(self.version_id),
                "document_id": str(source["document_id"]),
                "digest": str(source["digest"]),
                "version": 1,
                "confirmed_at": ctx.now.isoformat(),
                "revoked_at": None,
                "correction": None,
            },
        )
        return {
            "id": str(memory_id),
            "workspace_slug": self.workspace_slug,
            "preference": confirmed.preference,
            "version_id": str(self.version_id),
            "document_id": str(source["document_id"]),
            "digest": str(source["digest"]),
            "version": 1,
            "status": "confirmed",
        }
