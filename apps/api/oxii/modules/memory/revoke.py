from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from oxii.modules.memory.revocation import MemoryState, revoke_preference
from oxii.modules.workspace.operations import Command, Context, WorkspaceInput


class RevokeInput(WorkspaceInput):
    expected_version: int
    correction: str


class Revoke(RevokeInput, Command):
    memory_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("owner")
        record = await ctx.get("memory", self.memory_id)
        revoked_at = record.get("revoked_at")
        state = MemoryState(
            tenant_id=ctx.actor.tenant_id,
            owner_id=UUID(str(record["owner_id"])),
            memory_id=self.memory_id,
            version=int(record["version"]),
            revoked_at=datetime.fromisoformat(str(revoked_at)) if revoked_at else None,
            correction=record.get("correction"),
        )
        updated = revoke_preference(
            state, ctx.actor, self.expected_version, self.correction, ctx.now
        )
        revoked_at_iso = updated.revoked_at.isoformat() if updated.revoked_at is not None else None
        await ctx.put(
            "memory",
            self.memory_id,
            {
                **record,
                "owner_id": str(updated.owner_id),
                "version": updated.version,
                "revoked_at": revoked_at_iso,
                "revoked_by": str(ctx.actor.user_id),
                "correction": updated.correction,
            },
        )
        return {
            "id": str(self.memory_id),
            "workspace_slug": self.workspace_slug,
            "version": updated.version,
            "revoked_at": revoked_at_iso,
            "correction": updated.correction,
            "status": "revoked",
        }
