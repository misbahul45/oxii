from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import Field
from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.foundation.models import Product, StockBalance
from oxii.modules.workspace.operations import Command, Context, Data, verified_owner_context

StockQuantity = Annotated[Decimal, Field(max_digits=18, decimal_places=3)]


def line_total(quantity: Decimal, price: int) -> Decimal:
    total = quantity * price
    if total != total.to_integral_value():
        raise ValueError("Total per produk harus dalam rupiah utuh.")
    return total


class CommerceCommand(Command):
    async def verified_owner(self, ctx: Context) -> Context:
        return await verified_owner_context(ctx)


def as_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


async def load_product(ctx: Context, product_id: UUID) -> Product:
    product = await ctx.db.scalar(
        select(Product).where(
            Product.tenant_id == ctx.actor.tenant_id,
            Product.id == product_id,
        )
    )
    if product is None:
        raise ForbiddenError()
    return product


async def is_archived(ctx: Context, product_id: UUID) -> bool:
    return bool(await ctx.find("archived_product", product_id=str(product_id)))


async def effective_price(ctx: Context, product_id: UUID) -> Data:
    price = await ctx.get("product_price", product_id)
    if not price["active"]:
        raise ValueError("Product is archived")
    return price


async def lock_balance(ctx: Context, product_id: UUID) -> StockBalance:
    balance = await ctx.db.scalar(
        select(StockBalance)
        .where(
            StockBalance.tenant_id == ctx.actor.tenant_id,
            StockBalance.product_id == product_id,
        )
        .with_for_update()
    )
    if balance is None:
        balance = StockBalance(
            tenant_id=ctx.actor.tenant_id,
            product_id=product_id,
            quantity=Decimal(0),
            reserved=Decimal(0),
        )
        ctx.db.add(balance)
        await ctx.db.flush()
    return balance


def available(balance: StockBalance) -> Decimal:
    return balance.quantity - balance.reserved


async def branch_quantities(ctx: Context, balance: StockBalance, source: str) -> dict[str, Decimal]:
    saved = await ctx.lookup("stock_locations", balance.product_id)
    if not saved:
        return {source: balance.quantity}
    amounts = {code: Decimal(value) for code, value in saved["quantities"].items()}
    primary = str(saved["primary"])
    difference = balance.quantity - sum(amounts.values(), Decimal(0))
    if difference >= 0:
        amounts[primary] += difference
    else:
        for code in [primary, *sorted(set(amounts) - {primary})]:
            taken = min(amounts[code], -difference)
            amounts[code] -= taken
            difference += taken
            if not difference:
                break
    return {primary: amounts.pop(primary), **amounts}


async def sync_locations(ctx: Context, balance: StockBalance) -> None:
    quantities = await branch_quantities(ctx, balance, "")
    if "" not in quantities:
        await save_locations(ctx, balance.product_id, quantities)


async def save_locations(ctx: Context, product_id: UUID, quantities: dict[str, Decimal]) -> None:
    await ctx.put(
        "stock_locations",
        product_id,
        {
            "primary": next(iter(quantities)),
            "quantities": {code: str(value) for code, value in quantities.items()},
        },
    )
