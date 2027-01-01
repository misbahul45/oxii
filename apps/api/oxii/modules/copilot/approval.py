from uuid import UUID, uuid5

from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.copilot.ledger import read
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data, perform


async def pending(ctx: Context) -> list[Data]:
    ctx.require("owner")
    records = await ctx.db.execute(
        select(WorkspaceRecord.id, WorkspaceRecord.payload)
        .where(
            WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
            WorkspaceRecord.kind == "action_proposal",
            WorkspaceRecord.payload.contains({"status": "proposed", "kind": "price_change"}),
        )
        .order_by(WorkspaceRecord.payload["created_at"].astext.desc())
        .limit(10)
    )
    cards = []
    for key, row in records:
        if row["proposer_id"] == str(ctx.actor.user_id) or row.get(
            "payload_sha256"
        ) != price_payload_digest(row):
            continue
        product = await ctx.get("product", UUID(row["product_id"]))
        cards.append(
            {
                "action_id": str(key),
                "sku": product["sku"],
                "version": row["version"],
                "policy_version": row["policy_version"],
                "digest": row["payload_sha256"],
                "original_amount": row["original_amount"],
                "amount": row["amount"],
                "reason": row["reason"],
            }
        )
    return cards


async def accept(ctx: Context, run_id: UUID, action_id: UUID) -> Data:
    ctx.require("owner")
    run = await read(ctx, run_id)
    card = next(
        (
            c
            for e in run["events"]
            if e["kind"] == "approval.requested"
            for c in e["payload"]["items"]
            if c["action_id"] == str(action_id)
        ),
        None,
    )
    if not card or run["status"] != "completed":
        raise ForbiddenError()
    row = await ctx.get("action_proposal", action_id)
    if (
        row["version"] != card["version"]
        or row["policy_version"] != card["policy_version"]
        or card["digest"] != price_payload_digest(row)
        or card["digest"] != row.get("payload_sha256")
    ):
        raise ForbiddenError()
    price = await ctx.get("product_price", UUID(row["product_id"]))
    if (
        not price["active"]
        or price["amount"] != card["original_amount"]
        or price["version"] != row["original_version"]
    ):
        raise ForbiddenError()
    command = Approve(
        workspace_slug=row["workspace_slug"], action_id=action_id, expected_version=card["version"]
    )
    decision = await perform(ctx.db, ctx.actor, command, str(uuid5(run_id, str(action_id))))
    run.setdefault("decisions", {})[str(action_id)] = {
        "status": decision["status"],
        "expires_at": decision["expires_at"],
    }
    await ctx.put("chat_run", run_id, run)
    return decision


async def with_receipts(ctx: Context, run: Data) -> Data:
    ctx.require("owner")
    if run["owner_id"] != str(ctx.actor.user_id):
        raise ForbiddenError()
    decisions = run.get("decisions", {}).copy()
    for key, decision in decisions.items():
        proposal = await ctx.lookup("action_proposal", UUID(key))
        if not proposal or proposal.get("status") != "executed":
            continue
        receipt = await ctx.lookup("execution", UUID(proposal["execution_id"]))
        if (
            receipt
            and receipt.get("status") == "completed"
            and receipt["action_id"] == key
            and receipt["proposal_version"] == proposal["version"]
            and receipt["decision_id"] == proposal["decision_id"]
            and receipt["tenant_id"] == str(ctx.actor.tenant_id)
        ):
            decisions[key] = {
                **decision,
                "status": "executed",
                "execution_id": receipt["execution_id"],
                "completed_at": receipt["completed_at"],
            }
    return {**run, "decisions": decisions}
