from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.commerce.common import (
    CommerceCommand,
    StockQuantity,
    as_number,
    available,
    effective_price,
    is_archived,
    line_total,
    load_product,
    lock_balance,
    sync_locations,
)
from oxii.modules.foundation.models import (
    Customer,
    Order,
    OrderItem,
    Payment,
    StockBalance,
    StockReservation,
)
from oxii.modules.workspace.operations import Context, Data, WorkspaceInput


class SalesItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    quantity: StockQuantity = Field(gt=0)


class ConfirmOrder(CommerceCommand):
    customer_id: UUID
    reference: str = Field(min_length=1, max_length=200)
    items: list[SalesItemInput] = Field(min_length=1, max_length=100)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        customer = await ctx.db.scalar(
            select(Customer).where(Customer.tenant_id == tenant_id, Customer.id == self.customer_id)
        )
        if customer is None:
            raise ForbiddenError()
        if (
            await ctx.db.scalar(
                select(Order.id).where(
                    Order.tenant_id == tenant_id, Order.reference == self.reference
                )
            )
        ) is not None:
            raise ValueError("Order reference already in use")
        seen: set[UUID] = set()
        for item in self.items:
            if item.product_id in seen:
                raise ValueError("Duplicate product in order items")
            seen.add(item.product_id)
        priced = []
        for item in self.items:
            product = await load_product(ctx, item.product_id)
            if await is_archived(ctx, item.product_id):
                raise ValueError("Product is archived")
            price = await effective_price(ctx, item.product_id)
            priced.append((product, item, int(price["amount"])))
        reserved: list[tuple[StockBalance, Decimal]] = []
        for product, item, _amount in priced:
            balance = await lock_balance(ctx, product.id)
            if available(balance) < item.quantity:
                raise ValueError(f"Insufficient available stock for {product.sku}")
            reserved.append((balance, item.quantity))
        order = Order(
            tenant_id=tenant_id,
            customer_id=customer.id,
            reference=self.reference,
            status="confirmed",
        )
        ctx.db.add(order)
        await ctx.db.flush()
        total = Decimal(0)
        items_out = []
        reservations_out = []
        for (product, item, amount), (balance, quantity) in zip(priced, reserved, strict=True):
            order_item = OrderItem(
                tenant_id=tenant_id,
                order_id=order.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=amount,
            )
            ctx.db.add(order_item)
            await ctx.db.flush()
            reservation = StockReservation(
                tenant_id=tenant_id,
                order_item_id=order_item.id,
                quantity=item.quantity,
                status="active",
            )
            ctx.db.add(reservation)
            await ctx.db.flush()
            balance.reserved += quantity
            total += line_total(item.quantity, amount)
            items_out.append(
                {
                    "product_id": str(product.id),
                    "sku": product.sku,
                    "quantity": as_number(item.quantity),
                    "unit_price": amount,
                }
            )
            reservations_out.append(
                {
                    "reservation_id": str(reservation.id),
                    "product_id": str(product.id),
                    "quantity": as_number(item.quantity),
                    "status": "active",
                }
            )
        await ctx.db.flush()
        return {
            "order_id": str(order.id),
            "reference": order.reference,
            "status": "confirmed",
            "customer_id": str(customer.id),
            "items": items_out,
            "reservations": reservations_out,
            "total": as_number(total),
            "created_at": ctx.now.isoformat(),
        }


class CancelOrderInput(WorkspaceInput):
    reason: str = Field(default="", max_length=500)


class CancelOrder(CancelOrderInput, CommerceCommand):
    order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(Order)
            .where(Order.tenant_id == tenant_id, Order.id == self.order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        if await ctx.db.scalar(
            select(Payment.id).where(Payment.tenant_id == tenant_id, Payment.order_id == order.id)
        ):
            raise ValueError("Paid orders cannot be cancelled")
        if order.status in ("cancelled", "fulfilled"):
            raise ValueError(f"Cannot cancel an order in status {order.status}")
        items = (
            await ctx.db.scalars(
                select(OrderItem).where(
                    OrderItem.tenant_id == tenant_id, OrderItem.order_id == order.id
                )
            )
        ).all()
        released = []
        for item in items:
            reservation = await ctx.db.scalar(
                select(StockReservation)
                .where(
                    StockReservation.tenant_id == tenant_id,
                    StockReservation.order_item_id == item.id,
                    StockReservation.status == "active",
                )
                .with_for_update()
            )
            if reservation is None:
                continue
            balance = await lock_balance(ctx, item.product_id)
            balance.reserved -= reservation.quantity
            reservation.status = "released"
            released.append(
                {
                    "reservation_id": str(reservation.id),
                    "quantity": as_number(reservation.quantity),
                }
            )
        order.status = "cancelled"
        await ctx.db.flush()
        return {
            "order_id": str(order.id),
            "status": "cancelled",
            "released": released,
            "reason": self.reason,
            "cancelled_at": ctx.now.isoformat(),
        }


class RecordPaymentInput(WorkspaceInput):
    amount: int = Field(gt=0)
    currency: Literal["IDR"] = "IDR"
    reference: str | None = Field(default=None, min_length=1, max_length=200)


class RecordPayment(RecordPaymentInput, CommerceCommand):
    order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(Order)
            .where(Order.tenant_id == tenant_id, Order.id == self.order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        if order.status != "confirmed":
            raise ValueError("Pembayaran memerlukan pesanan terkonfirmasi.")
        items = (
            await ctx.db.scalars(
                select(OrderItem).where(
                    OrderItem.tenant_id == tenant_id, OrderItem.order_id == order.id
                )
            )
        ).all()
        total = sum((item.quantity * item.unit_price for item in items), Decimal(0))
        paid = sum(
            (
                await ctx.db.scalars(
                    select(Payment.amount).where(
                        Payment.tenant_id == tenant_id, Payment.order_id == order.id
                    )
                )
            ).all(),
            Decimal(0),
        )
        balance = total - paid
        if Decimal(self.amount) > balance:
            raise ValueError("Payment exceeds remaining order balance")
        reference = self.reference or f"pay-{uuid4().hex[:16]}"
        if (
            await ctx.db.scalar(
                select(Payment.id).where(
                    Payment.tenant_id == tenant_id, Payment.reference == reference
                )
            )
        ) is not None:
            raise ValueError("Payment reference already in use")
        payment = Payment(
            tenant_id=tenant_id,
            order_id=order.id,
            reference=reference,
            amount=self.amount,
        )
        ctx.db.add(payment)
        await ctx.db.flush()
        remaining = balance - Decimal(self.amount)
        return {
            "payment_id": str(payment.id),
            "order_id": str(order.id),
            "reference": reference,
            "amount": self.amount,
            "currency": self.currency,
            "paid": as_number(paid + Decimal(self.amount)),
            "balance": as_number(remaining),
            "status": "paid" if remaining == 0 else "partially_paid",
            "recorded_at": ctx.now.isoformat(),
        }


class ReturnItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    quantity: StockQuantity = Field(gt=0)


class RecordReturnInput(WorkspaceInput):
    items: list[ReturnItemInput] = Field(min_length=1, max_length=100)
    refund_amount: int = Field(ge=0)
    reason: str = Field(min_length=1, max_length=500)


class RecordReturn(RecordReturnInput, CommerceCommand):
    order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(Order)
            .where(Order.tenant_id == tenant_id, Order.id == self.order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        if order.status != "fulfilled":
            raise ValueError("Only fulfilled orders can be returned")
        items = (
            await ctx.db.scalars(
                select(OrderItem).where(
                    OrderItem.tenant_id == tenant_id, OrderItem.order_id == order.id
                )
            )
        ).all()
        by_product = {item.product_id: item for item in items}
        remaining = {item.product_id: item.quantity for item in items}
        for record in await ctx.find("return", order_id=str(order.id)):
            for line in record["items"]:
                remaining[UUID(line["product_id"])] -= Decimal(str(line["quantity"]))
        returned_items = []
        for entry in self.items:
            item = by_product.get(entry.product_id)
            if item is None:
                raise ValueError("Returned product is not part of the order")
            if entry.quantity > remaining[entry.product_id]:
                raise ValueError("Return quantity exceeds fulfilled quantity")
            remaining[entry.product_id] -= entry.quantity
            returned_items.append(
                {
                    "product_id": str(entry.product_id),
                    "quantity": as_number(entry.quantity),
                }
            )
        paid = sum(
            (
                await ctx.db.scalars(
                    select(Payment.amount).where(
                        Payment.tenant_id == tenant_id, Payment.order_id == order.id
                    )
                )
            ).all(),
            Decimal(0),
        )
        refunded = sum(
            Decimal(str(row["amount"])) for row in await ctx.find("refund", order_id=str(order.id))
        )
        if Decimal(self.refund_amount) + refunded > paid:
            raise ValueError("Refund exceeds captured payments")
        return_id = uuid4()
        refund_id = uuid4()
        await ctx.put(
            "return",
            return_id,
            {
                "return_id": str(return_id),
                "tenant_id": str(tenant_id),
                "order_id": str(order.id),
                "items": returned_items,
                "reason": self.reason,
                "refund_id": str(refund_id),
                "status": "returned",
                "created_at": ctx.now.isoformat(),
            },
        )
        await ctx.put(
            "refund",
            refund_id,
            {
                "refund_id": str(refund_id),
                "tenant_id": str(tenant_id),
                "order_id": str(order.id),
                "return_id": str(return_id),
                "amount": self.refund_amount,
                "currency": "IDR",
                "status": "refunded",
                "created_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "return_id": str(return_id),
            "refund_id": str(refund_id),
            "order_id": str(order.id),
            "refund_amount": self.refund_amount,
            "items": returned_items,
            "status": "refunded",
            "recorded_at": ctx.now.isoformat(),
        }


class FulfillOrderInput(WorkspaceInput):
    proof: str = Field(min_length=1, max_length=1000)
    carrier: str = Field(default="", max_length=100)


class FulfillOrder(FulfillOrderInput, CommerceCommand):
    order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(Order)
            .where(Order.tenant_id == tenant_id, Order.id == self.order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        if order.status == "fulfilled":
            raise ValueError("Order already fulfilled")
        if order.status != "confirmed":
            raise ValueError("Only confirmed orders can be fulfilled")
        items = (
            await ctx.db.scalars(
                select(OrderItem).where(
                    OrderItem.tenant_id == tenant_id, OrderItem.order_id == order.id
                )
            )
        ).all()
        total = sum((item.quantity * item.unit_price for item in items), Decimal(0))
        paid = sum(
            (
                await ctx.db.scalars(
                    select(Payment.amount).where(
                        Payment.tenant_id == tenant_id, Payment.order_id == order.id
                    )
                )
            ).all(),
            Decimal(0),
        )
        if paid < total:
            raise ValueError("Order is not fully paid")
        for item in items:
            reservation = await ctx.db.scalar(
                select(StockReservation)
                .where(
                    StockReservation.tenant_id == tenant_id,
                    StockReservation.order_item_id == item.id,
                    StockReservation.status == "active",
                )
                .with_for_update()
            )
            balance = await lock_balance(ctx, item.product_id)
            if reservation is None or reservation.quantity != item.quantity:
                raise ValueError("Pesanan memerlukan cadangan aktif untuk seluruh barang.")
            reservation.status = "consumed"
            balance.reserved -= reservation.quantity
            balance.quantity -= item.quantity
            await sync_locations(ctx, balance)
        order.status = "fulfilled"
        order.fulfilled_at = ctx.now
        fulfillment_id = uuid4()
        await ctx.put(
            "fulfillment",
            fulfillment_id,
            {
                "fulfillment_id": str(fulfillment_id),
                "tenant_id": str(tenant_id),
                "order_id": str(order.id),
                "proof": self.proof,
                "carrier": self.carrier,
                "status": "fulfilled",
                "fulfilled_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "fulfillment_id": str(fulfillment_id),
            "order_id": str(order.id),
            "status": "fulfilled",
            "proof": self.proof,
            "fulfilled_at": ctx.now.isoformat(),
        }
