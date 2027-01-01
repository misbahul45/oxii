from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data


class RecordMarketObservation(Command):
    product: str = Field(min_length=1, max_length=200)
    competitor: str = Field(min_length=1, max_length=200)
    price: int = Field(ge=0, lt=10**15)
    source: str | None = Field(default=None, max_length=500)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        source = (self.source or "").strip()
        if not source:
            raise ValueError("A source is required to record a competitor price")
        observation_id = uuid4()
        observed_at = ctx.now.isoformat()
        await ctx.put(
            "market_observation",
            observation_id,
            {
                "observation_id": str(observation_id),
                "product": self.product.strip(),
                "competitor": self.competitor.strip(),
                "price": self.price,
                "source": source,
                "observed_at": observed_at,
                "version": 1,
                "actor_id": str(ctx.actor.user_id),
            },
        )
        return {
            "observation_id": str(observation_id),
            "status": "recorded",
            "product": self.product.strip(),
            "competitor": self.competitor.strip(),
            "price": self.price,
            "source": source,
            "observed_at": observed_at,
        }


class CompareMarketObservations(Command):
    observation_ids: list[UUID] = Field(min_length=2, max_length=20)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        unique_ids = list(dict.fromkeys(self.observation_ids))
        if len(unique_ids) < 2:
            raise ValueError("At least two distinct observations are required")
        records = []
        for observation_id in unique_ids:
            record = await ctx.lookup("market_observation", observation_id)
            if (
                record is None
                or not str(record.get("product") or "").strip()
                or not str(record.get("source") or "").strip()
            ):
                raise ValueError("Comparison observation cannot be verified")
            records.append(record)
        records.sort(key=lambda row: (str(row["observed_at"]), int(row["price"])))
        prices = [int(row["price"]) for row in records]
        items = [
            {
                "observation_id": row["observation_id"],
                "product": row["product"],
                "competitor": row.get("competitor"),
                "price": int(row["price"]),
                "source": row["source"],
                "observed_at": row["observed_at"],
            }
            for row in records
        ]
        price_spread = max(prices) - min(prices)
        comparison_id = uuid4()
        await ctx.put(
            "market_comparison",
            comparison_id,
            {
                "comparison_id": str(comparison_id),
                "observation_ids": [row["observation_id"] for row in records],
                "items": items,
                "price_spread": price_spread,
                "actor_id": str(ctx.actor.user_id),
                "created_at": ctx.now.isoformat(),
            },
        )
        return {
            "comparison_id": str(comparison_id),
            "status": "compared",
            "items": items,
            "price_spread": price_spread,
        }
