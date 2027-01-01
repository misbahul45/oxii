from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.errors import ForbiddenError
from oxii.modules.foundation.models import (
    FinancialAccount,
    FinancialTransaction,
    Product,
    ProductPrice,
    PurchaseOrderItem,
    StockBalance,
)
from oxii.modules.workspace.operations import Data

ORDERS_WITH_TOTALS_SQL = text(
    """
    SELECT o.id AS id,
           o.reference AS reference,
           o.status AS status,
           o.fulfilled_at AS fulfilled_at,
           o.created_at AS created_at,
           COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_amount
    FROM orders o
    LEFT JOIN order_items oi ON oi.tenant_id = o.tenant_id AND oi.order_id = o.id
    WHERE o.tenant_id = :tenant_id
    GROUP BY o.id
    ORDER BY o.created_at DESC
    LIMIT :limit
    """
)


async def get_account(db: AsyncSession, tenant_id: UUID, account_id: UUID) -> FinancialAccount:
    account = (
        await db.execute(
            select(FinancialAccount).where(
                FinancialAccount.tenant_id == tenant_id, FinancialAccount.id == account_id
            )
        )
    ).scalar_one_or_none()
    if account is None:
        raise ForbiddenError()
    return account


async def reference_posted(db: AsyncSession, tenant_id: UUID, reference: str) -> bool:
    row = (
        await db.execute(
            select(FinancialTransaction.id)
            .where(
                FinancialTransaction.tenant_id == tenant_id,
                FinancialTransaction.reference == reference,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    return row is not None


async def add_transaction(
    db: AsyncSession, *, tenant_id: UUID, account_id: UUID, reference: str, amount: int
) -> FinancialTransaction:
    transaction = FinancialTransaction(
        tenant_id=tenant_id, account_id=account_id, reference=reference, amount=amount
    )
    db.add(transaction)
    await db.flush()
    return transaction


async def account_balance(db: AsyncSession, tenant_id: UUID, account_id: UUID) -> int:
    row = (
        await db.execute(
            select(func.coalesce(func.sum(FinancialTransaction.amount), 0)).where(
                FinancialTransaction.tenant_id == tenant_id,
                FinancialTransaction.account_id == account_id,
            )
        )
    ).scalar_one_or_none()
    return int(row or 0)


async def cash_position(db: AsyncSession, tenant_id: UUID) -> int:
    row = (
        await db.execute(
            select(func.coalesce(func.sum(FinancialTransaction.amount), 0)).where(
                FinancialTransaction.tenant_id == tenant_id
            )
        )
    ).scalar_one_or_none()
    return int(row or 0)


async def base_cost(db: AsyncSession, tenant_id: UUID, product_id: UUID) -> int | None:
    row = (
        await db.execute(
            select(PurchaseOrderItem.unit_price)
            .where(
                PurchaseOrderItem.tenant_id == tenant_id,
                PurchaseOrderItem.product_id == product_id,
            )
            .order_by(PurchaseOrderItem.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return None if row is None else int(row)


async def stock_levels(db: AsyncSession, tenant_id: UUID) -> list[Data]:
    rows = (
        await db.execute(
            select(StockBalance.product_id, StockBalance.quantity, StockBalance.reserved)
            .where(StockBalance.tenant_id == tenant_id)
            .order_by(StockBalance.product_id)
        )
    ).all()
    return [
        {"product_id": str(row[0]), "quantity": int(row[1]), "reserved": int(row[2])}
        for row in rows
    ]


async def list_accounts(db: AsyncSession, tenant_id: UUID) -> list[Data]:
    rows = (
        await db.execute(
            select(
                FinancialAccount.id,
                FinancialAccount.code,
                FinancialAccount.name,
                func.coalesce(func.sum(FinancialTransaction.amount), 0),
            )
            .outerjoin(
                FinancialTransaction,
                (FinancialTransaction.tenant_id == FinancialAccount.tenant_id)
                & (FinancialTransaction.account_id == FinancialAccount.id),
            )
            .where(FinancialAccount.tenant_id == tenant_id)
            .group_by(FinancialAccount.id)
            .order_by(FinancialAccount.code)
        )
    ).all()
    return [
        {"id": str(row[0]), "code": row[1], "name": row[2], "balance": int(row[3])} for row in rows
    ]


async def list_transactions(db: AsyncSession, tenant_id: UUID, limit: int = 100) -> list[Data]:
    rows = (
        await db.execute(
            select(
                FinancialTransaction.id,
                FinancialTransaction.account_id,
                FinancialTransaction.reference,
                FinancialTransaction.amount,
                FinancialTransaction.created_at,
            )
            .where(FinancialTransaction.tenant_id == tenant_id)
            .order_by(FinancialTransaction.created_at.desc())
            .limit(limit)
        )
    ).all()
    return [
        {
            "id": str(row[0]),
            "account_id": str(row[1]),
            "reference": row[2],
            "amount": int(row[3]),
            "created_at": row[4].isoformat(),
        }
        for row in rows
    ]


async def list_orders(db: AsyncSession, tenant_id: UUID, limit: int = 100) -> list[Data]:
    rows = (
        await db.execute(ORDERS_WITH_TOTALS_SQL, {"tenant_id": tenant_id, "limit": limit})
    ).all()
    return [
        {
            "id": str(row.id),
            "reference": row.reference,
            "status": row.status,
            "fulfilled_at": row.fulfilled_at.isoformat() if row.fulfilled_at else None,
            "created_at": row.created_at.isoformat(),
            "total_amount": int(row.total_amount),
        }
        for row in rows
    ]


async def list_products(db: AsyncSession, tenant_id: UUID, now: datetime) -> list[Data]:
    rows = (
        await db.execute(
            select(Product.id, Product.sku, Product.name)
            .where(Product.tenant_id == tenant_id)
            .order_by(Product.sku)
        )
    ).all()
    products: list[Data] = []
    for product_id, sku, name in rows:
        price_row = (
            await db.execute(
                select(ProductPrice.amount)
                .where(
                    ProductPrice.tenant_id == tenant_id,
                    ProductPrice.product_id == product_id,
                    ProductPrice.effective_at <= now,
                )
                .order_by(ProductPrice.effective_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        stock_rows = (
            await db.execute(
                select(StockBalance.quantity, StockBalance.reserved).where(
                    StockBalance.tenant_id == tenant_id, StockBalance.product_id == product_id
                )
            )
        ).all()
        stock_row = stock_rows[0] if stock_rows else None
        products.append(
            {
                "id": str(product_id),
                "sku": sku,
                "name": name,
                "price": None if price_row is None else int(price_row),
                "stock": 0 if stock_row is None else int(stock_row[0]),
                "reserved": 0 if stock_row is None else int(stock_row[1]),
            }
        )
    return products
