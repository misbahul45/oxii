from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.security import Identity
from oxii.modules.commerce.common import as_number
from oxii.modules.foundation.models import (
    Branch,
    BusinessProfile,
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductPrice,
    PurchaseOrder,
    PurchaseOrderItem,
    StockBalance,
    StockReservation,
    Supplier,
)
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Data, open_context, verified_owner_context


async def commerce_snapshot(db: AsyncSession, actor: Identity, slug: str) -> Data:
    ctx = await verified_owner_context(await open_context(db, actor, slug))
    tenant_id = ctx.actor.tenant_id
    now = ctx.now

    products = (
        await db.scalars(
            select(Product).where(Product.tenant_id == tenant_id).order_by(Product.sku)
        )
    ).all()
    archived_ids = {
        str(record["product_id"])
        for record in (
            await db.scalars(
                select(WorkspaceRecord.payload).where(
                    WorkspaceRecord.tenant_id == tenant_id,
                    WorkspaceRecord.kind == "archived_product",
                )
            )
        ).all()
    }
    latest_price: dict[UUID, ProductPrice] = {}
    for price in (
        await db.scalars(
            select(ProductPrice)
            .where(ProductPrice.tenant_id == tenant_id, ProductPrice.effective_at <= now)
            .order_by(ProductPrice.product_id, ProductPrice.effective_at.desc())
        )
    ).all():
        latest_price.setdefault(price.product_id, price)

    product_by_id = {product.id: product for product in products}
    products_out = [
        {
            "id": str(product.id),
            "sku": product.sku,
            "name": product.name,
            "archived": str(product.id) in archived_ids,
            "price": as_number(latest_price[product.id].amount)
            if product.id in latest_price
            else None,
            "created_at": product.created_at.isoformat(),
        }
        for product in products
    ]

    orders = (
        await db.scalars(
            select(Order).where(Order.tenant_id == tenant_id).order_by(Order.created_at)
        )
    ).all()
    order_items = (
        await db.scalars(select(OrderItem).where(OrderItem.tenant_id == tenant_id))
    ).all()
    items_by_order: dict[UUID, list[OrderItem]] = defaultdict(list)
    for item in order_items:
        items_by_order[item.order_id].append(item)
    payments = (await db.scalars(select(Payment).where(Payment.tenant_id == tenant_id))).all()
    paid_by_order: dict[UUID, Decimal] = defaultdict(lambda: Decimal(0))
    payment_rows: dict[UUID, list[Data]] = defaultdict(list)
    for payment in payments:
        payment_rows[payment.order_id].append(
            {
                "reference": payment.reference,
                "amount": as_number(payment.amount),
                "currency": "IDR",
                "created_at": payment.created_at.isoformat(),
            }
        )
        paid_by_order[payment.order_id] += payment.amount
    customers = {
        customer.id: customer
        for customer in (
            await db.scalars(select(Customer).where(Customer.tenant_id == tenant_id))
        ).all()
    }
    deliveries = {row["order_id"]: row for row in await ctx.find("fulfillment")}
    refunds = {row["return_id"]: row["amount"] for row in await ctx.find("refund")}
    returns: dict[str, list[Data]] = defaultdict(list)
    for row in await ctx.find("return"):
        returns[row["order_id"]].append(
            {
                "reason": row["reason"],
                "created_at": row["created_at"],
                "items": row["items"],
                "refund_amount": refunds.get(row["return_id"]),
            }
        )
    orders_out = []
    for order in orders:
        items = items_by_order.get(order.id, [])
        total = sum((item.quantity * item.unit_price for item in items), Decimal(0))
        paid = paid_by_order.get(order.id, Decimal(0))
        customer = customers.get(order.customer_id)
        orders_out.append(
            {
                "id": str(order.id),
                "reference": order.reference,
                "status": order.status,
                "customer_id": str(order.customer_id),
                "customer_code": customer.code if customer else None,
                "customer_name": customer.name if customer else None,
                "items": [
                    {
                        "id": str(item.id),
                        "product_id": str(item.product_id),
                        "sku": product_by_id[item.product_id].sku
                        if item.product_id in product_by_id
                        else None,
                        "quantity": as_number(item.quantity),
                        "unit_price": as_number(item.unit_price),
                    }
                    for item in items
                ],
                "total": as_number(total),
                "paid": as_number(paid),
                "payments": payment_rows[order.id],
                "proof": deliveries.get(str(order.id), {}).get("proof"),
                "carrier": deliveries.get(str(order.id), {}).get("carrier"),
                "returns": returns[str(order.id)],
                "balance": as_number(total - paid),
                "fulfilled_at": order.fulfilled_at.isoformat() if order.fulfilled_at else None,
                "created_at": order.created_at.isoformat(),
            }
        )

    reservations = (
        await db.scalars(
            select(StockReservation)
            .where(StockReservation.tenant_id == tenant_id)
            .order_by(StockReservation.created_at)
        )
    ).all()
    item_by_id = {item.id: item for item in order_items}
    reservations_out = [
        {
            "id": str(reservation.id),
            "order_item_id": str(reservation.order_item_id),
            "order_id": str(item_by_id[reservation.order_item_id].order_id)
            if reservation.order_item_id in item_by_id
            else None,
            "product_id": str(item_by_id[reservation.order_item_id].product_id)
            if reservation.order_item_id in item_by_id
            else None,
            "quantity": as_number(reservation.quantity),
            "status": reservation.status,
            "created_at": reservation.created_at.isoformat(),
        }
        for reservation in reservations
    ]

    balances = (
        await db.scalars(
            select(StockBalance)
            .where(StockBalance.tenant_id == tenant_id)
            .order_by(StockBalance.id)
        )
    ).all()
    allocations = {
        row.id: row.payload["quantities"]
        for row in await db.scalars(
            select(WorkspaceRecord).where(
                WorkspaceRecord.tenant_id == tenant_id, WorkspaceRecord.kind == "stock_locations"
            )
        )
    }
    stock_out = [
        {
            "product_id": str(balance.product_id),
            "sku": product_by_id[balance.product_id].sku
            if balance.product_id in product_by_id
            else None,
            "quantity": as_number(balance.quantity),
            "reserved": as_number(balance.reserved),
            "locations": [
                {"code": code, "quantity": as_number(Decimal(value))}
                for code, value in sorted(allocations.get(balance.product_id, {}).items())
            ],
            "available": as_number(balance.quantity - balance.reserved),
        }
        for balance in balances
    ]

    purchase_orders = (
        await db.scalars(
            select(PurchaseOrder)
            .where(PurchaseOrder.tenant_id == tenant_id)
            .order_by(PurchaseOrder.created_at)
        )
    ).all()
    purchase_items = (
        await db.scalars(select(PurchaseOrderItem).where(PurchaseOrderItem.tenant_id == tenant_id))
    ).all()
    purchase_items_by_order: dict[UUID, list[PurchaseOrderItem]] = defaultdict(list)
    for purchase_item in purchase_items:
        purchase_items_by_order[purchase_item.purchase_order_id].append(purchase_item)
    suppliers = {
        supplier.id: supplier
        for supplier in (
            await db.scalars(select(Supplier).where(Supplier.tenant_id == tenant_id))
        ).all()
    }
    totals = {
        str(record["purchase_order_id"]): record
        for record in (
            await db.scalars(
                select(WorkspaceRecord.payload).where(
                    WorkspaceRecord.tenant_id == tenant_id,
                    WorkspaceRecord.kind == "purchase_order_total",
                )
            )
        ).all()
    }
    receipts = {
        f"{record['purchase_order_id']}:{record['product_id']}": record
        for record in (
            await db.scalars(
                select(WorkspaceRecord.payload).where(
                    WorkspaceRecord.tenant_id == tenant_id,
                    WorkspaceRecord.kind == "purchase_receipt",
                )
            )
        ).all()
    }
    purchases_out = []
    for purchase in purchase_orders:
        po_items = purchase_items_by_order.get(purchase.id, [])
        ordered_total = sum((po_item.quantity for po_item in po_items), Decimal(0))
        received_total = sum(
            (
                Decimal(str(receipts[f"{purchase.id}:{po_item.product_id}"]["received"]))
                if f"{purchase.id}:{po_item.product_id}" in receipts
                else Decimal(0)
                for po_item in po_items
            ),
            Decimal(0),
        )
        total_record = totals.get(str(purchase.id))
        supplier = suppliers.get(purchase.supplier_id)
        purchases_out.append(
            {
                "id": str(purchase.id),
                "reference": purchase.reference,
                "supplier_id": str(purchase.supplier_id),
                "supplier_code": supplier.code if supplier else None,
                "supplier_name": supplier.name if supplier else None,
                "items": [
                    {
                        "id": str(po_item.id),
                        "product_id": str(po_item.product_id),
                        "sku": product_by_id[po_item.product_id].sku
                        if po_item.product_id in product_by_id
                        else None,
                        "quantity": as_number(po_item.quantity),
                        "unit_price": as_number(po_item.unit_price),
                        "received": as_number(
                            Decimal(
                                str(receipts[f"{purchase.id}:{po_item.product_id}"]["received"])
                            )
                        )
                        if f"{purchase.id}:{po_item.product_id}" in receipts
                        else 0,
                        "remaining": as_number(
                            po_item.quantity
                            - (
                                Decimal(
                                    str(receipts[f"{purchase.id}:{po_item.product_id}"]["received"])
                                )
                                if f"{purchase.id}:{po_item.product_id}" in receipts
                                else Decimal(0)
                            )
                        ),
                    }
                    for po_item in po_items
                ],
                "total": as_number(Decimal(str(total_record["total"]))) if total_record else None,
                "status": "received"
                if ordered_total > 0 and received_total >= ordered_total
                else "ordered",
                "created_at": purchase.created_at.isoformat(),
            }
        )

    branches = (
        await db.scalars(select(Branch).where(Branch.tenant_id == tenant_id).order_by(Branch.code))
    ).all()
    suppliers_list = (
        await db.scalars(
            select(Supplier).where(Supplier.tenant_id == tenant_id).order_by(Supplier.code)
        )
    ).all()
    profile = await db.scalar(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id))

    return {
        "workspace_slug": slug,
        "currency": profile.currency if profile else "IDR",
        "products": products_out,
        "customers": [
            {"id": str(customer.id), "code": customer.code, "name": customer.name}
            for customer in customers.values()
        ],
        "orders": orders_out,
        "reservations": reservations_out,
        "purchases": purchases_out,
        "stock": stock_out,
        "branches": [
            {"id": str(branch.id), "code": branch.code, "name": branch.name} for branch in branches
        ],
        "suppliers": [
            {"id": str(supplier.id), "code": supplier.code, "name": supplier.name}
            for supplier in suppliers_list
        ],
    }
