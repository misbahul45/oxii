from sqlalchemy import func, select

from oxii.modules.foundation.models import Customer, Order
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data


async def _records(ctx: Context, kind: str) -> list[Data]:
    rows = await ctx.db.execute(
        select(WorkspaceRecord.id, WorkspaceRecord.payload)
        .where(
            WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
            WorkspaceRecord.kind == kind,
        )
        .order_by(WorkspaceRecord.payload["created_at"].astext.desc(), WorkspaceRecord.id)
    )
    return [{**payload, "id": str(record_id)} for record_id, payload in rows.all()]


async def growth_data(ctx: Context, workspace_slug: str) -> Data:
    ctx.require("owner", "USER")
    tenant_id = ctx.actor.tenant_id
    customers = (
        (
            await ctx.db.execute(
                select(Customer)
                .where(Customer.tenant_id == tenant_id)
                .order_by(Customer.created_at, Customer.id)
            )
        )
        .scalars()
        .all()
    )
    contacts = {str(row["customer_id"]): row for row in await ctx.find("customer_contact")}
    order_counts = dict(
        (
            await ctx.db.execute(
                select(Order.customer_id, func.count())
                .where(Order.tenant_id == tenant_id)
                .group_by(Order.customer_id)
            )
        ).all()
    )
    customer_list = [
        {
            "id": str(customer.id),
            "customer_id": str(customer.id),
            "code": customer.code,
            "name": customer.name,
            "status": "active",
            "created_at": customer.created_at.isoformat(),
            "contact": contacts.get(str(customer.id)),
            "order_count": int(order_counts.get(customer.id, 0)),
        }
        for customer in customers
    ]
    conversations = await _records(ctx, "conversation")
    leads = [row for row in conversations if not row.get("customer_id")]
    return {
        "workspace_slug": workspace_slug,
        "customers": customer_list,
        "conversations": conversations,
        "leads": leads,
        "strategies": await _records(ctx, "strategy_plan"),
        "reviews": await _records(ctx, "strategy_review"),
        "observations": await _records(ctx, "market_observation"),
        "comparisons": await _records(ctx, "market_comparison"),
        "campaigns": await _records(ctx, "campaign"),
    }
