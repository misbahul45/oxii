from datetime import datetime
from typing import Any
from uuid import UUID

from oxii.modules.actions.cancellation import ProposalState, cancel
from oxii.modules.workspace.operations import BusinessCommand, Context, WorkspaceInput


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class CancelInput(WorkspaceInput):
    expected_version: int
    reason: str


class Cancel(CancelInput, BusinessCommand):
    legacy_role = "manager"
    action_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("manager", "owner")
        record = await ctx.get("action_proposal", self.action_id)
        item = ProposalState(
            tenant_id=UUID(str(record["tenant_id"])),
            proposal_id=self.action_id,
            proposal_version=int(record["version"]),
            status=str(record["status"]),
            actor_id=UUID(str(record["actor_id"])) if record.get("actor_id") else None,
            reason=record.get("cancel_reason"),
            recorded_at=_parse(record.get("recorded_at")),
        )
        result = cancel(item, ctx.actor, self.expected_version, self.reason, ctx.now)
        await ctx.put(
            "action_proposal",
            self.action_id,
            {
                **record,
                "status": result.status,
                "actor_id": str(result.actor_id) if result.actor_id else None,
                "cancel_reason": result.reason,
                "recorded_at": result.recorded_at.isoformat() if result.recorded_at else None,
            },
        )
        receipt = {
            "action_id": str(self.action_id),
            "status": result.status,
            "version": result.proposal_version,
            "actor_id": str(result.actor_id) if result.actor_id else None,
            "reason": result.reason,
            "recorded_at": result.recorded_at.isoformat() if result.recorded_at else None,
        }
        await ctx.put("action_cancellation", self.action_id, receipt)
        return receipt
