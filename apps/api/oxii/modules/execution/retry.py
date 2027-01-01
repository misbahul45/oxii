from datetime import datetime
from typing import Any
from uuid import UUID

from oxii.modules.execution.resume import Step, retry_step
from oxii.modules.workspace.operations import BusinessCommand, Context, WorkspaceInput


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class RetryInput(WorkspaceInput):
    pass


class Retry(RetryInput, BusinessCommand):
    legacy_role = "operator"
    execution_id: UUID

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("operator", "owner")
        record = await ctx.get("execution", self.execution_id)
        steps = tuple(
            Step(
                step_id=UUID(str(row["step_id"])),
                status=str(row["status"]),
                attempts=int(row["attempts"]),
                max_attempts=int(row["max_attempts"]),
                lease_until=_parse(row.get("lease_until")),
            )
            for row in record["steps"]
        )
        failed = [step for step in steps if step.status == "failed"]
        if len(failed) != 1:
            raise ValueError("Exactly one failed step can be retried")
        resumed = retry_step(
            steps, failed[0].step_id, expected_attempt=failed[0].attempts, now=ctx.now
        )
        serialized = [
            {**original, "status": step.status, "attempts": step.attempts}
            for original, step in zip(record["steps"], resumed, strict=True)
        ]
        selected = next(row for row in serialized if row["status"] == "retrying")
        if record["status"] != "failed" or selected["name"] != "verify_price":
            raise ValueError("Only a failed price verification can resume safely")
        if selected.get("failure_class", "transient") != "transient":
            raise ValueError("Only transient verification errors are retryable")
        price = await ctx.get("product_price", UUID(record["result"]["product_id"]))
        if (
            not price["active"]
            or price["amount"] != record["result"]["to_amount"]
            or ("price_version" in record and price["version"] != record["price_version"])
        ):
            raise ValueError("Price verification failed")
        selected.update(status="completed", lease_until=None)
        selected.pop("failure_class", None)
        await ctx.put(
            "execution",
            self.execution_id,
            {
                **record,
                "status": "completed",
                "steps": serialized,
                "updated_at": ctx.now.isoformat(),
                "completed_at": ctx.now.isoformat(),
            },
        )
        return {
            "execution_id": str(self.execution_id),
            "status": "completed",
            "steps": serialized,
        }
