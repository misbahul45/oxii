import uuid
from datetime import datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from oxii.core.database import Base


class BusinessProfile(Base):
    __tablename__ = "business_profiles"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", name="uq_business_profiles_tenant_id"),
        sa.CheckConstraint("currency='IDR'", name="valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(sa.String(200))
    currency: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Branch(Base):
    __tablename__ = "branches"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "code", name="uq_branches_code"),)

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(sa.String(200))
    code: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_customers_identity"),
        sa.UniqueConstraint("tenant_id", "code", name="uq_customers_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(sa.String(200))
    code: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_products_identity"),
        sa.UniqueConstraint("tenant_id", "sku", name="uq_products_sku"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    sku: Mapped[str] = mapped_column(sa.String(200))
    name: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class ProductPrice(Base):
    __tablename__ = "product_prices"
    __table_args__ = (
        sa.UniqueConstraint(
            "tenant_id", "product_id", "effective_at", name="uq_product_prices_product_id"
        ),
        sa.CheckConstraint("amount>=0", name="valid"),
        sa.ForeignKeyConstraint(["tenant_id", "product_id"], ["products.tenant_id", "products.id"]),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    amount: Mapped[Decimal] = mapped_column(sa.Numeric(20, 0))
    effective_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class StockBalance(Base):
    __tablename__ = "stock_balances"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "product_id", name="uq_stock_balances_product_id"),
        sa.CheckConstraint("quantity>=reserved AND reserved>=0", name="valid"),
        sa.ForeignKeyConstraint(["tenant_id", "product_id"], ["products.tenant_id", "products.id"]),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    quantity: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    reserved: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_orders_identity"),
        sa.UniqueConstraint("tenant_id", "reference", name="uq_orders_reference"),
        sa.CheckConstraint("status IN ('draft','confirmed','cancelled','fulfilled')", name="valid"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "customer_id"], ["customers.tenant_id", "customers.id"]
        ),
        sa.Index("ix_orders_customer_id", "tenant_id", "customer_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    customer_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    reference: Mapped[str] = mapped_column(sa.String(200))
    status: Mapped[str] = mapped_column(sa.String(200))
    fulfilled_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_order_items_identity"),
        sa.UniqueConstraint("tenant_id", "order_id", "product_id", name="uq_order_items_order_id"),
        sa.CheckConstraint("quantity>0 AND unit_price>=0", name="valid"),
        sa.ForeignKeyConstraint(["tenant_id", "order_id"], ["orders.tenant_id", "orders.id"]),
        sa.ForeignKeyConstraint(["tenant_id", "product_id"], ["products.tenant_id", "products.id"]),
        sa.Index("ix_order_items_product_id", "tenant_id", "product_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    order_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    product_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    quantity: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    unit_price: Mapped[Decimal] = mapped_column(sa.Numeric(20, 0))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class StockReservation(Base):
    __tablename__ = "stock_reservations"
    __table_args__ = (
        sa.UniqueConstraint(
            "tenant_id", "order_item_id", name="uq_stock_reservations_order_item_id"
        ),
        sa.CheckConstraint(
            "quantity>0 AND status IN ('active','released','consumed')", name="valid"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "order_item_id"], ["order_items.tenant_id", "order_items.id"]
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    order_item_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    quantity: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    status: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class StockMove(Base):
    __tablename__ = "stock_moves"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "reference", name="uq_stock_moves_reference"),
        sa.CheckConstraint("quantity<>0", name="valid"),
        sa.ForeignKeyConstraint(["tenant_id", "product_id"], ["products.tenant_id", "products.id"]),
        sa.Index("ix_stock_moves_product_id", "tenant_id", "product_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    reference: Mapped[str] = mapped_column(sa.String(200))
    quantity: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "reference", name="uq_payments_reference"),
        sa.CheckConstraint("amount>0", name="valid"),
        sa.ForeignKeyConstraint(["tenant_id", "order_id"], ["orders.tenant_id", "orders.id"]),
        sa.Index("ix_payments_order_id", "tenant_id", "order_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    order_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    reference: Mapped[str] = mapped_column(sa.String(200))
    amount: Mapped[Decimal] = mapped_column(sa.Numeric(20, 0))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_suppliers_identity"),
        sa.UniqueConstraint("tenant_id", "code", name="uq_suppliers_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    code: Mapped[str] = mapped_column(sa.String(200))
    name: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_purchase_orders_identity"),
        sa.UniqueConstraint("tenant_id", "reference", name="uq_purchase_orders_reference"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "supplier_id"], ["suppliers.tenant_id", "suppliers.id"]
        ),
        sa.Index("ix_purchase_orders_supplier_id", "tenant_id", "supplier_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    supplier_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    reference: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"
    __table_args__ = (
        sa.UniqueConstraint(
            "tenant_id",
            "purchase_order_id",
            "product_id",
            name="uq_purchase_order_items_purchase_order_id",
        ),
        sa.CheckConstraint("quantity>0 AND unit_price>=0", name="valid"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "purchase_order_id"], ["purchase_orders.tenant_id", "purchase_orders.id"]
        ),
        sa.ForeignKeyConstraint(["tenant_id", "product_id"], ["products.tenant_id", "products.id"]),
        sa.Index("ix_purchase_order_items_product_id", "tenant_id", "product_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    purchase_order_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    product_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    quantity: Mapped[Decimal] = mapped_column(sa.Numeric(18, 3))
    unit_price: Mapped[Decimal] = mapped_column(sa.Numeric(20, 0))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class FinancialAccount(Base):
    __tablename__ = "financial_accounts"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "id", name="uq_financial_accounts_identity"),
        sa.UniqueConstraint("tenant_id", "code", name="uq_financial_accounts_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    code: Mapped[str] = mapped_column(sa.String(200))
    name: Mapped[str] = mapped_column(sa.String(200))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "reference", name="uq_financial_transactions_reference"),
        sa.CheckConstraint("amount<>0", name="valid"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "account_id"], ["financial_accounts.tenant_id", "financial_accounts.id"]
        ),
        sa.Index("ix_financial_transactions_account_id", "tenant_id", "account_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid(), sa.ForeignKey("tenants.id"))
    account_id: Mapped[uuid.UUID] = mapped_column(sa.Uuid())
    reference: Mapped[str] = mapped_column(sa.String(200))
    amount: Mapped[Decimal] = mapped_column(sa.Numeric(20, 0))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
