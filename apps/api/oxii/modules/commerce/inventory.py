from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.commerce.common import (
    CommerceCommand,
    StockQuantity,
    as_number,
    available,
    branch_quantities,
    load_product,
    lock_balance,
    save_locations,
    sync_locations,
)
from oxii.modules.foundation.models import Branch, Order, OrderItem, StockMove, StockReservation
from oxii.modules.workspace.operations import Context, Data, WorkspaceInput


class ReserveStock(CommerceCommand):
    order_item_id: UUID
    quantity: StockQuantity = Field(gt=0)
    expected_available: StockQuantity | None = Field(default=None, ge=0)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        item = await ctx.db.scalar(
            select(OrderItem)
            .where(OrderItem.tenant_id == tenant_id, OrderItem.id == self.order_item_id)
            .with_for_update()
        )
        if item is None:
            raise ForbiddenError()
        balance = await lock_balance(ctx, item.product_id)
        current = available(balance)
        if self.expected_available is not None and current != self.expected_available:
            raise ValueError("Available stock changed since read")
        state = await ctx.db.scalar(
            select(Order.status).where(Order.tenant_id == tenant_id, Order.id == item.order_id)
        )
        if (
            state not in ("draft", "confirmed")
            or self.quantity > item.quantity
            or (state == "confirmed" and self.quantity != item.quantity)
        ):
            raise ValueError("Invalid reservation quantity or order state")
        reservation = await ctx.db.scalar(
            select(StockReservation)
            .where(
                StockReservation.tenant_id == tenant_id,
                StockReservation.order_item_id == item.id,
            )
            .with_for_update()
        )
        if reservation is not None and reservation.status != "released":
            raise ValueError("Reservation already exists for this order item")
        if current < self.quantity:
            raise ValueError("Insufficient available stock")
        if reservation is None:
            reservation = StockReservation(tenant_id=tenant_id, order_item_id=item.id)
            ctx.db.add(reservation)
        reservation.quantity = self.quantity
        reservation.status = "active"
        balance.reserved += self.quantity
        await ctx.db.flush()
        return {
            "reservation_id": str(reservation.id),
            "order_item_id": str(item.id),
            "product_id": str(item.product_id),
            "quantity": as_number(self.quantity),
            "status": "reserved",
            "available": as_number(current - self.quantity),
        }


class ReleaseReservationInput(WorkspaceInput):
    reason: str = Field(default="", max_length=500)


class ReleaseReservation(ReleaseReservationInput, CommerceCommand):
    reservation_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        reservation = await ctx.db.scalar(
            select(StockReservation)
            .where(
                StockReservation.tenant_id == tenant_id,
                StockReservation.id == self.reservation_id,
            )
            .with_for_update()
        )
        if reservation is None:
            raise ForbiddenError()
        if reservation.status != "active":
            raise ValueError("Only active reservations can be released")
        item = await ctx.db.scalar(
            select(OrderItem).where(
                OrderItem.tenant_id == tenant_id, OrderItem.id == reservation.order_item_id
            )
        )
        if item is None:
            raise ForbiddenError()
        balance = await lock_balance(ctx, item.product_id)
        balance.reserved -= reservation.quantity
        reservation.status = "released"
        await ctx.db.flush()
        return {
            "reservation_id": str(reservation.id),
            "status": "released",
            "quantity": as_number(reservation.quantity),
            "available": as_number(available(balance)),
            "released_at": ctx.now.isoformat(),
        }


class TransferStock(CommerceCommand):
    product_id: UUID
    quantity: StockQuantity = Field(gt=0)
    from_branch: str = Field(min_length=1, max_length=200)
    to_branch: str = Field(min_length=1, max_length=200)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        if self.from_branch == self.to_branch:
            raise ValueError("Transfer branches must differ")
        product = await load_product(ctx, self.product_id)
        branches = (
            await ctx.db.scalars(
                select(Branch).where(
                    Branch.tenant_id == tenant_id,
                    Branch.code.in_((self.from_branch, self.to_branch)),
                )
            )
        ).all()
        codes = {branch.code for branch in branches}
        if self.from_branch not in codes or self.to_branch not in codes:
            raise ValueError("Unknown branch")
        balance = await lock_balance(ctx, product.id)
        if available(balance) < self.quantity:
            raise ValueError("Insufficient available stock")
        amounts = await branch_quantities(ctx, balance, self.from_branch)
        if amounts.get(self.from_branch, Decimal(0)) < self.quantity:
            raise ValueError("Insufficient stock at source branch")
        amounts[self.from_branch] -= self.quantity
        amounts[self.to_branch] = amounts.get(self.to_branch, Decimal(0)) + self.quantity
        await save_locations(ctx, product.id, amounts)
        transfer_id = uuid4()
        ctx.db.add(
            StockMove(
                tenant_id=tenant_id,
                product_id=product.id,
                reference=f"transfer:{transfer_id}:out",
                quantity=-self.quantity,
            )
        )
        ctx.db.add(
            StockMove(
                tenant_id=tenant_id,
                product_id=product.id,
                reference=f"transfer:{transfer_id}:in",
                quantity=self.quantity,
            )
        )
        await ctx.put(
            "stock_transfer",
            transfer_id,
            {
                "transfer_id": str(transfer_id),
                "tenant_id": str(tenant_id),
                "product_id": str(product.id),
                "sku": product.sku,
                "quantity": str(self.quantity),
                "from_branch": self.from_branch,
                "to_branch": self.to_branch,
                "status": "transferred",
                "transferred_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "transfer_id": str(transfer_id),
            "status": "transferred",
            "product_id": str(product.id),
            "quantity": as_number(self.quantity),
            "from_branch": self.from_branch,
            "to_branch": self.to_branch,
            "available": as_number(available(balance)),
        }


class ReconcileStock(CommerceCommand):
    product_id: UUID
    physical_count: StockQuantity = Field(ge=0)
    expected_quantity: StockQuantity = Field(ge=0)
    approved: bool

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        if not self.approved:
            raise ValueError("Physical count requires approval")
        product = await load_product(ctx, self.product_id)
        balance = await lock_balance(ctx, product.id)
        if balance.quantity != self.expected_quantity:
            raise ValueError("Stock balance changed since read")
        if self.physical_count < balance.reserved:
            raise ValueError("Jumlah fisik lebih kecil dari stok yang dicadangkan.")
        difference = self.physical_count - balance.quantity
        reconciliation_id = uuid4()
        if difference != 0:
            ctx.db.add(
                StockMove(
                    tenant_id=tenant_id,
                    product_id=product.id,
                    reference=f"reconciliation:{reconciliation_id}",
                    quantity=difference,
                )
            )
        balance.quantity = self.physical_count
        await sync_locations(ctx, balance)
        await ctx.put(
            "stock_reconciliation",
            reconciliation_id,
            {
                "reconciliation_id": str(reconciliation_id),
                "tenant_id": str(tenant_id),
                "product_id": str(product.id),
                "sku": product.sku,
                "previous_quantity": str(balance.quantity - difference),
                "physical_count": str(self.physical_count),
                "difference": str(difference),
                "status": "reconciled",
                "reconciled_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "reconciliation_id": str(reconciliation_id),
            "status": "reconciled",
            "product_id": str(product.id),
            "previous_quantity": as_number(balance.quantity - difference),
            "physical_count": as_number(self.physical_count),
            "difference": as_number(difference),
            "quantity": as_number(balance.quantity),
        }
