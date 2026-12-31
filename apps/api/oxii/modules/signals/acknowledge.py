from datetime import datetime
from typing import Any
from uuid import UUID, uuid5

from pydantic import Field

from oxii.modules.signals.acknowledgement import Signal, acknowledge
from oxii.modules.signals.review import ReviewSignal
from oxii.modules.workspace.operations import Command, Context, WorkspaceInput


class AcknowledgeInput(WorkspaceInput):
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=2000)


class Acknowledge(AcknowledgeInput, Command):
    alert_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("owner")
        stored = await ctx.get("alerts", self.alert_id)
        if stored["status"] == "reviewed":
            review = ReviewSignal.model_validate(
                {
                    "workspace_slug": self.workspace_slug,
                    **{
                        k: stored[k]
                        for k in ("baseline_start", "baseline_end", "current_start", "current_end")
                    },
                }
            )
            fresh = await review.calculate(ctx)
            if fresh["evidence_version"] != stored["evidence_version"]:
                raise ValueError("Refresh the evidence before acknowledgement")
        recorded_at = stored.get("recorded_at")
        actor_id = stored.get("actor_id")
        signal = Signal(
            tenant_id=UUID(stored["tenant_id"]),
            signal_id=UUID(stored["alert_id"]),
            evidence_version=int(stored["evidence_version"]),
            status=stored["status"],
            actor_id=UUID(actor_id) if actor_id else None,
            reason=stored.get("reason"),
            recorded_at=datetime.fromisoformat(recorded_at) if recorded_at else None,
        )
        updated = acknowledge(signal, ctx.actor, self.expected_version, self.reason, ctx.now)
        record = dict(stored)
        record.update(
            {
                "status": updated.status,
                "actor_id": str(updated.actor_id) if updated.actor_id else None,
                "reason": updated.reason,
                "recorded_at": updated.recorded_at.isoformat() if updated.recorded_at else None,
            }
        )
        await ctx.put("alerts", self.alert_id, record)
        history_id = uuid5(self.alert_id, str(updated.evidence_version))
        await ctx.put("signal_acknowledgement", history_id, record)
        return {
            "alert_id": str(self.alert_id),
            "tenant_id": str(ctx.actor.tenant_id),
            "status": updated.status,
            "evidence_version": updated.evidence_version,
            "actor_id": str(updated.actor_id) if updated.actor_id else None,
            "reason": updated.reason,
            "recorded_at": updated.recorded_at.isoformat() if updated.recorded_at else None,
        }
