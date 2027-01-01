from uuid import UUID

import sqlalchemy as sa
from pydantic import Field
from sqlalchemy import select

from oxii.modules.commerce.common import CommerceCommand, load_product
from oxii.modules.foundation.models import Order, OrderItem, Product, ProductPrice, StockReservation
from oxii.modules.workspace.operations import Context, Data, WorkspaceInput


class RegisterProduct(CommerceCommand):
    sku: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=200)
    price: int | None = Field(default=None, ge=0)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        existing = await ctx.db.scalar(
            select(Product.id).where(
                Product.tenant_id == ctx.actor.tenant_id,
                Product.sku == self.sku,
            )
        )
        if existing is not None:
            raise ValueError("SKU already in use")
        product = Product(tenant_id=ctx.actor.tenant_id, sku=self.sku, name=self.name)
        ctx.db.add(product)
        await ctx.db.flush()
        if self.price is not None:
            ctx.db.add(
                ProductPrice(
                    tenant_id=ctx.actor.tenant_id,
                    product_id=product.id,
                    effective_at=ctx.now,
                    amount=self.price,
                )
            )
            await ctx.db.flush()
        return {
            "product_id": str(product.id),
            "sku": product.sku,
            "name": product.name,
            "status": "active",
            "price": self.price,
            "created_at": ctx.now.isoformat(),
        }


class ArchiveProductInput(WorkspaceInput):
    reason: str = Field(default="", max_length=500)


class ArchiveProduct(ArchiveProductInput, CommerceCommand):
    product_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        product = await load_product(ctx, self.product_id)
        open_order = await ctx.db.scalar(
            select(OrderItem.id)
            .join(
                Order,
                sa.and_(
                    Order.tenant_id == OrderItem.tenant_id,
                    Order.id == OrderItem.order_id,
                ),
            )
            .where(
                OrderItem.tenant_id == ctx.actor.tenant_id,
                OrderItem.product_id == product.id,
                Order.status.in_(("draft", "confirmed")),
            )
        )
        if open_order is not None:
            raise ValueError("Product has open orders")
        active_reservation = await ctx.db.scalar(
            select(StockReservation.id)
            .join(
                OrderItem,
                sa.and_(
                    OrderItem.tenant_id == StockReservation.tenant_id,
                    OrderItem.id == StockReservation.order_item_id,
                ),
            )
            .where(
                StockReservation.tenant_id == ctx.actor.tenant_id,
                OrderItem.product_id == product.id,
                StockReservation.status == "active",
            )
        )
        if active_reservation is not None:
            raise ValueError("Product has active stock reservations")
        await ctx.put(
            "archived_product",
            product.id,
            {
                "product_id": str(product.id),
                "sku": product.sku,
                "reason": self.reason,
                "archived_by": str(ctx.actor.user_id),
                "archived_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "product_id": str(product.id),
            "sku": product.sku,
            "status": "archived",
            "archived_at": ctx.now.isoformat(),
        }
