from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.commerce.common import (
    CommerceCommand,
    available,
    effective_price,
    is_archived,
    line_total,
    lock_balance,
)
from oxii.modules.commerce.sales import ConfirmOrder
from oxii.modules.foundation.models import Customer, Order, OrderItem, StockReservation
from oxii.modules.workspace.operations import Context, Data


async def current_price(ctx: Context, product_id: UUID) -> int:
    if await is_archived(ctx, product_id):
        raise ValueError("Produk sudah diarsipkan.")
    return int((await effective_price(ctx, product_id))["amount"])


class SaveDraft(ConfirmOrder):
    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant = ctx.actor.tenant_id
        if not await ctx.db.scalar(
            select(Customer.id).where(Customer.tenant_id == tenant, Customer.id == self.customer_id)
        ):
            raise ForbiddenError()
        if await ctx.db.scalar(
            select(Order.id).where(Order.tenant_id == tenant, Order.reference == self.reference)
        ):
            raise ValueError("Referensi pesanan sudah digunakan.")
        if len({item.product_id for item in self.items}) != len(self.items):
            raise ValueError("Gabungkan produk yang sama dalam satu baris.")
        order = Order(
            tenant_id=tenant, customer_id=self.customer_id, reference=self.reference, status="draft"
        )
        ctx.db.add(order)
        await ctx.db.flush()
        for item in self.items:
            price = await current_price(ctx, item.product_id)
            ctx.db.add(
                OrderItem(
                    tenant_id=tenant,
                    order_id=order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    unit_price=price,
                )
            )
        return {"order_id": str(order.id), "reference": self.reference, "status": "draft"}


class ConfirmDraft(CommerceCommand):
    order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(Order)
            .where(Order.tenant_id == tenant, Order.id == self.order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        if order.status != "draft":
            raise ValueError("Hanya draf yang bisa dikonfirmasi.")
        lines = (
            await ctx.db.scalars(
                select(OrderItem).where(
                    OrderItem.tenant_id == tenant, OrderItem.order_id == order.id
                )
            )
        ).all()
        if not lines:
            raise ValueError("Pesanan tanpa barang tidak bisa dikonfirmasi.")
        total = Decimal(0)
        for line in lines:
            price = await current_price(ctx, line.product_id)
            total += line_total(line.quantity, price)
            balance = await lock_balance(ctx, line.product_id)
            reservation = await ctx.db.scalar(
                select(StockReservation)
                .where(
                    StockReservation.tenant_id == tenant, StockReservation.order_item_id == line.id
                )
                .with_for_update()
            )
            if reservation is None:
                reservation = StockReservation(tenant_id=tenant, order_item_id=line.id)
                ctx.db.add(reservation)
            elif reservation.status == "active":
                balance.reserved -= reservation.quantity
            elif reservation.status != "released":
                raise ValueError("Cadangan sudah digunakan.")
            if available(balance) < line.quantity:
                raise ValueError("Stok tidak cukup untuk pesanan.")
            balance.reserved += line.quantity
            reservation.status = "active"
            reservation.quantity = line.quantity
            line.unit_price = Decimal(price)
        if total != int(total):
            raise ValueError("Total harus dalam rupiah penuh.")
        order.status = "confirmed"
        return {
            "order_id": str(order.id),
            "reference": order.reference,
            "status": order.status,
            "total": int(total),
        }
