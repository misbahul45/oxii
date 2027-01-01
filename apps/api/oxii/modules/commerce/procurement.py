from decimal import Decimal
from uuid import UUID, uuid4, uuid5

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.commerce.common import (
    CommerceCommand,
    StockQuantity,
    as_number,
    line_total,
    load_product,
    lock_balance,
    sync_locations,
)
from oxii.modules.foundation.models import (
    PurchaseOrder,
    PurchaseOrderItem,
    StockMove,
    Supplier,
)
from oxii.modules.workspace.operations import Context, Data, WorkspaceInput


class PurchaseItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    quantity: StockQuantity
    unit_price: int = Field(ge=0)


class CreatePurchaseOrder(CommerceCommand):
    supplier_id: UUID
    reference: str | None = Field(default=None, min_length=1, max_length=200)
    items: list[PurchaseItemInput] = Field(min_length=1, max_length=100)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        supplier = await ctx.db.scalar(
            select(Supplier).where(Supplier.tenant_id == tenant_id, Supplier.id == self.supplier_id)
        )
        if supplier is None:
            raise ForbiddenError()
        for item in self.items:
            if item.quantity <= 0:
                raise ValueError("Quantity must be positive")
        seen: set[UUID] = set()
        for item in self.items:
            if item.product_id in seen:
                raise ValueError("Duplicate product in purchase order items")
            seen.add(item.product_id)
            await load_product(ctx, item.product_id)
        reference = self.reference or f"po-{uuid4().hex[:12]}"
        if (
            await ctx.db.scalar(
                select(PurchaseOrder.id).where(
                    PurchaseOrder.tenant_id == tenant_id,
                    PurchaseOrder.reference == reference,
                )
            )
        ) is not None:
            raise ValueError("Purchase order reference already in use")
        order = PurchaseOrder(tenant_id=tenant_id, supplier_id=supplier.id, reference=reference)
        ctx.db.add(order)
        await ctx.db.flush()
        total = Decimal(0)
        items_out = []
        for item in self.items:
            order_item = PurchaseOrderItem(
                tenant_id=tenant_id,
                purchase_order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
            )
            ctx.db.add(order_item)
            await ctx.db.flush()
            total += line_total(item.quantity, item.unit_price)
            items_out.append(
                {
                    "purchase_order_item_id": str(order_item.id),
                    "product_id": str(item.product_id),
                    "quantity": as_number(item.quantity),
                    "unit_price": item.unit_price,
                }
            )
        await ctx.put(
            "purchase_order_total",
            order.id,
            {
                "purchase_order_id": str(order.id),
                "tenant_id": str(tenant_id),
                "total": str(total),
                "currency": "IDR",
            },
        )
        await ctx.db.flush()
        return {
            "purchase_order_id": str(order.id),
            "reference": reference,
            "supplier_id": str(supplier.id),
            "status": "ordered",
            "total": as_number(total),
            "items": items_out,
            "created_at": ctx.now.isoformat(),
        }


class ReceiptItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    received_quantity: StockQuantity


class RecordReceiptInput(WorkspaceInput):
    items: list[ReceiptItemInput] = Field(min_length=1, max_length=100)


class RecordReceipt(RecordReceiptInput, CommerceCommand):
    purchase_order_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        order = await ctx.db.scalar(
            select(PurchaseOrder)
            .where(PurchaseOrder.tenant_id == tenant_id, PurchaseOrder.id == self.purchase_order_id)
            .with_for_update()
        )
        if order is None:
            raise ForbiddenError()
        order_items = (
            await ctx.db.scalars(
                select(PurchaseOrderItem).where(
                    PurchaseOrderItem.tenant_id == tenant_id,
                    PurchaseOrderItem.purchase_order_id == order.id,
                )
            )
        ).all()
        by_product = {item.product_id: item for item in order_items}
        for entry in self.items:
            if entry.product_id not in by_product:
                raise ValueError("Product is not part of the purchase order")
            if entry.received_quantity <= 0:
                raise ValueError("Received quantity must be positive")
        receipt_id = uuid4()
        items_out = []
        for entry in self.items:
            order_item = by_product[entry.product_id]
            key = uuid5(order.id, f"receipt:{entry.product_id}")
            record = await ctx.lookup("purchase_receipt", key) or {
                "purchase_order_id": str(order.id),
                "product_id": str(entry.product_id),
                "ordered": str(order_item.quantity),
                "received": "0",
            }
            received_total = Decimal(str(record["received"])) + entry.received_quantity
            if received_total > order_item.quantity:
                raise ValueError("Received quantity exceeds ordered quantity")
            balance = await lock_balance(ctx, entry.product_id)
            balance.quantity += entry.received_quantity
            await sync_locations(ctx, balance)
            ctx.db.add(
                StockMove(
                    tenant_id=tenant_id,
                    product_id=entry.product_id,
                    reference=f"receipt:{receipt_id}:{entry.product_id}",
                    quantity=entry.received_quantity,
                )
            )
            await ctx.put(
                "purchase_receipt",
                key,
                {
                    **record,
                    "received": str(received_total),
                    "remaining": str(order_item.quantity - received_total),
                    "updated_at": ctx.now.isoformat(),
                },
            )
            items_out.append(
                {
                    "product_id": str(entry.product_id),
                    "received_quantity": as_number(entry.received_quantity),
                    "received_total": as_number(received_total),
                    "remaining": as_number(order_item.quantity - received_total),
                }
            )
        status = "partially_received"
        fully_received = True
        for item in order_items:
            receipt_record = await ctx.lookup(
                "purchase_receipt", uuid5(order.id, f"receipt:{item.product_id}")
            )
            received = Decimal(str(receipt_record["received"])) if receipt_record else Decimal(0)
            if received < item.quantity:
                fully_received = False
        if fully_received:
            status = "received"
        await ctx.put(
            "goods_receipt",
            receipt_id,
            {
                "receipt_id": str(receipt_id),
                "tenant_id": str(tenant_id),
                "purchase_order_id": str(order.id),
                "items": items_out,
                "status": status,
                "received_at": ctx.now.isoformat(),
            },
        )
        await ctx.db.flush()
        return {
            "receipt_id": str(receipt_id),
            "purchase_order_id": str(order.id),
            "status": status,
            "items": items_out,
        }
