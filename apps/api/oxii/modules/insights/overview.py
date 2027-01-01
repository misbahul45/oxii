from oxii.modules.analytics.metrics import CURRENCY
from oxii.modules.insights.repository import (
    list_accounts,
    list_orders,
    list_products,
    list_transactions,
)
from oxii.modules.workspace.operations import Context, Data


async def read_insights(ctx: Context, workspace_slug: str) -> Data:
    ctx.require("owner")
    tenant_id = ctx.actor.tenant_id
    settings = await ctx.lookup("settings", tenant_id) or {}
    timezone = settings.get("timezone")
    accounts = await list_accounts(ctx.db, tenant_id)
    transactions = await list_transactions(ctx.db, tenant_id)
    orders = await list_orders(ctx.db, tenant_id)
    products = await list_products(ctx.db, tenant_id, ctx.now)
    missing: list[str] = []
    if not isinstance(timezone, str) or not timezone.strip():
        missing.append("configure_timezone")
    if not accounts:
        missing.append("create_financial_account")
    if not products:
        missing.append("register_product")
    return {
        "workspace": {
            "slug": workspace_slug,
            "tenant_id": str(tenant_id),
            "timezone": timezone,
            "currency": CURRENCY,
        },
        "setup": {"required": bool(missing), "missing": missing},
        "accounts": accounts,
        "transactions": transactions,
        "orders": orders,
        "products": products,
        "snapshots": await ctx.find("business_snapshots"),
        "metrics": await ctx.find("metric_snapshots"),
        "scenarios": await ctx.find("simulation_scenarios"),
        "outcomes": await ctx.find("outcome"),
        "executions": [
            {"execution_id": row["execution_id"], "completed_at": row["completed_at"]}
            for row in await ctx.find("execution")
            if row.get("status") == "completed"
            and row.get("completed_at")
            and row.get("execution_id")
        ],
        "feedback": await ctx.find("outcome_feedback"),
        "cards": await ctx.find("command_center_cards"),
        "summary_period": await ctx.lookup("summary_period", tenant_id),
    }
