import sqlalchemy as sa
from alembic import op

revision = "d337ac110001"
down_revision = "d30000000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "billing_invoices",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("subscription_id", sa.Uuid(), nullable=False),
        sa.Column("subscription_version", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_invoice_id", sa.String(120), nullable=False),
        sa.Column("amount", sa.String(13), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="IDR"),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_account_id", sa.Uuid()),
        sa.Column("reason", sa.String(180), nullable=False),
        sa.Column("request_id", sa.String(128), nullable=False),
        sa.Column("key_hash", sa.String(64)),
        sa.Column("request_hash", sa.String(64)),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["business_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subscription_id"], ["billing_subscriptions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("provider", "provider_invoice_id", name="uq_invoice_provider_invoice"),
        sa.UniqueConstraint("business_id", "key_hash", name="uq_invoice_business_key"),
        sa.CheckConstraint("subscription_version >= 1", name="invoice_subscription_version_positive"),
        sa.CheckConstraint("plan_version >= 1", name="invoice_plan_version_positive"),
        sa.CheckConstraint("period_end > period_start", name="invoice_period_ordered"),
        sa.CheckConstraint(
            "status IN ('OPEN','PAID','VOID')", name="invoice_status_valid"
        ),
        sa.CheckConstraint(
            "amount ~ '^(0|[1-9][0-9]{0,12})$'", name="invoice_amount_digits"
        ),
        sa.CheckConstraint("currency = 'IDR'", name="invoice_currency_idr"),
    )
    op.create_index(
        "ix_billing_invoices_business_issued",
        "billing_invoices",
        ["business_id", "issued_at"],
    )
    op.create_table(
        "billing_payments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("invoice_id", sa.Uuid(), nullable=False),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_payment_id", sa.String(120), nullable=False),
        sa.Column("event_id", sa.String(160), nullable=False),
        sa.Column("amount", sa.String(13), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="IDR"),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["invoice_id"], ["billing_invoices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "invoice_id", "provider_payment_id", name="uq_payment_invoice_provider_payment"
        ),
        sa.UniqueConstraint("provider", "event_id", name="uq_payment_provider_event"),
        sa.CheckConstraint("status IN ('VERIFIED','REJECTED')", name="payment_status_valid"),
        sa.CheckConstraint("amount ~ '^(0|[1-9][0-9]{0,12})$'", name="payment_amount_digits"),
        sa.CheckConstraint("currency = 'IDR'", name="payment_currency_idr"),
    )
    op.create_index(
        "ix_billing_payments_business_recorded",
        "billing_payments",
        ["business_id", "recorded_at"],
    )
    op.create_table(
        "billing_webhook_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("event_id", sa.String(160), nullable=False),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("outcome", sa.String(24), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("provider", "event_id", name="uq_webhook_provider_event"),
        sa.CheckConstraint(
            "outcome IN ('APPLIED','DUPLICATE','IGNORED','REJECTED')",
            name="webhook_outcome_valid",
        ),
    )


def downgrade() -> None:
    op.drop_table("billing_webhook_events")
    op.drop_table("billing_payments")
    op.drop_table("billing_invoices")
