from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import Field

from oxii.modules.insights.repository import base_cost
from oxii.modules.workspace.operations import Command, Context, Data


class SimulatePriceChange(Command):
    product_id: UUID
    price_change_percent: int = Field(default=10, ge=1, le=100)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        await ctx.get("product", self.product_id)
        price_info = await ctx.get("product_price", self.product_id)
        if not price_info.get("active"):
            raise ValueError("Product has no active price")
        price = int(price_info["amount"])
        cost = await base_cost(ctx.db, ctx.actor.tenant_id, self.product_id)
        if cost is None:
            raise ValueError("Base cost is unknown for the product")
        projected_price = price * (100 + self.price_change_percent) // 100
        scenario_id = uuid4()
        record: Data = {
            "scenario_id": str(scenario_id),
            "product_id": str(self.product_id),
            "status": "simulated",
            "assumptions": {
                "price_change_percent": self.price_change_percent,
                "base_cost": cost,
                "current_price": price,
                "current_price_version": int(price_info["version"]),
            },
            "baseline": {"price": price, "cost": cost, "margin": price - cost},
            "projected": {"price": projected_price, "margin": projected_price - cost},
            "margin_delta": projected_price - price,
            "created_at": ctx.now.isoformat(),
        }
        await ctx.put("simulation_scenarios", scenario_id, record)
        return record


class CompareScenarios(Command):
    scenario_ids: list[UUID] = Field(min_length=2, max_length=20)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        scenarios: list[Data] = []
        for scenario_id in self.scenario_ids:
            scenario = await ctx.get("simulation_scenarios", scenario_id)
            assumptions = scenario.get("assumptions") or {}
            baseline = scenario.get("baseline") or {}
            if (
                not scenario.get("product_id")
                or "price_change_percent" not in assumptions
                or "current_price" not in assumptions
                or "price" not in baseline
                or "cost" not in baseline
            ):
                raise ValueError("Scenario assumptions are incomplete")
            product_id = UUID(scenario["product_id"])
            price_info = await ctx.get("product_price", product_id)
            cost = await base_cost(ctx.db, ctx.actor.tenant_id, product_id)
            if (
                not price_info.get("active")
                or int(price_info["amount"]) != int(baseline["price"])
                or cost != int(baseline["cost"])
            ):
                raise ValueError("Scenario baseline is stale")
            scenarios.append(scenario)
        comparison_id = uuid5(
            NAMESPACE_URL,
            f"oxii/scenario-comparison/{ctx.actor.tenant_id}/"
            + "/".join(sorted(str(scenario_id) for scenario_id in self.scenario_ids)),
        )
        record: Data = {
            "comparison_id": str(comparison_id),
            "status": "compared",
            "scenarios": scenarios,
        }
        await ctx.put("scenario_comparisons", comparison_id, record)
        return record
