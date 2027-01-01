from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import Field

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.workspace.operations import BusinessCommand, Context, WorkspaceInput


@dataclass(frozen=True, slots=True)
class RevisionState:
    tenant_id: UUID
    proposal_id: UUID
    proposal_version: int
    status: str
    proposer_id: UUID
    actor_id: UUID | None = None
    reason: str | None = None
    source_version: int | None = None
    recorded_at: datetime | None = None


def request_revision(
    item: RevisionState, actor: Identity, expected_version: int, reason: str, now: datetime
) -> RevisionState:
    if actor.tenant_id != item.tenant_id or actor.role not in {"manager", "owner"}:
        raise ForbiddenError("RevisionState access denied")
    if expected_version < 1 or item.proposal_version != expected_version:
        raise ValueError("Refresh the proposal before continuing")
    if not reason.strip() or now.utcoffset() is None:
        raise ValueError("Reason and timezone-aware timestamp required")
    if (
        item.actor_id == actor.user_id
        and item.status == "revision"
        and item.reason == reason.strip()
    ):
        return item
    if item.status != "proposed":
        raise ValueError("Only proposed actions can be sent back for revision")
    if actor.user_id == item.proposer_id:
        raise ForbiddenError("The proposer cannot request a revision of their own action")
    return replace(
        item,
        status="revision",
        actor_id=actor.user_id,
        reason=reason.strip(),
        source_version=item.proposal_version,
        recorded_at=now,
    )


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class RevisionInput(WorkspaceInput):
    expected_version: int
    reason: str = Field(min_length=1, max_length=2000)


class RequestRevision(RevisionInput, BusinessCommand):
    legacy_role = "manager"
    action_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("manager", "owner")
        record = await ctx.get("action_proposal", self.action_id)
        item = RevisionState(
            tenant_id=UUID(str(record["tenant_id"])),
            proposal_id=self.action_id,
            proposal_version=int(record["version"]),
            status=str(record["status"]),
            proposer_id=UUID(str(record["proposer_id"])),
            actor_id=UUID(str(record["actor_id"])) if record.get("actor_id") else None,
            reason=record.get("revision_reason"),
            source_version=(
                int(record["source_version"]) if record.get("source_version") is not None else None
            ),
            recorded_at=_parse(record.get("revision_at")),
        )
        result = request_revision(item, ctx.actor, self.expected_version, self.reason, ctx.now)
        decision_id = uuid4()
        decision = {
            "tenant_id": str(ctx.actor.tenant_id),
            "decision_id": str(decision_id),
            "proposal_id": str(self.action_id),
            "proposal_version": result.proposal_version,
            "source_version": result.source_version,
            "policy_version": str(record.get("policy_version", "")),
            "proposer_id": str(record["proposer_id"]),
            "actor_id": str(result.actor_id) if result.actor_id else None,
            "decision": "revision_requested",
            "reason": result.reason,
            "recorded_at": result.recorded_at.isoformat() if result.recorded_at else None,
        }
        await ctx.put("approval_decision", decision_id, decision)
        await ctx.put(
            "action_proposal",
            self.action_id,
            {
                **record,
                "status": result.status,
                "actor_id": str(result.actor_id) if result.actor_id else None,
                "revision_reason": result.reason,
                "source_version": result.source_version,
                "revision_at": result.recorded_at.isoformat() if result.recorded_at else None,
                "decision_id": str(decision_id),
            },
        )
        return {
            "decision_id": str(decision_id),
            "action_id": str(self.action_id),
            "status": result.status,
            "version": result.proposal_version,
            "source_version": result.source_version,
            "actor_id": str(result.actor_id) if result.actor_id else None,
            "reason": result.reason,
            "recorded_at": result.recorded_at.isoformat() if result.recorded_at else None,
        }
