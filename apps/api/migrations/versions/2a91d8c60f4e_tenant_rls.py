from alembic import op

revision = "2a91d8c60f4e"
down_revision = "c617a30bf821"
branch_labels = None
depends_on = None

TENANT_TABLES = (
    "business_profiles",
    "branches",
    "customers",
    "products",
    "product_prices",
    "stock_balances",
    "orders",
    "order_items",
    "stock_reservations",
    "stock_moves",
    "payments",
    "suppliers",
    "purchase_orders",
    "purchase_order_items",
    "financial_accounts",
    "financial_transactions",
)


def upgrade() -> None:
    for table in TENANT_TABLES:
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(
            f"CREATE POLICY tenant_isolation ON \"{table}\" "
            "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
        )


def downgrade() -> None:
    for table in reversed(TENANT_TABLES):
        op.execute(f'DROP POLICY tenant_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
