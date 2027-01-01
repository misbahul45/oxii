import sqlalchemy as sa
from alembic import op

revision = "c4f9a2d81e73"
down_revision = "b7c31a9d524e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "billing_subscriptions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_account_id", sa.Uuid()),
        sa.Column("reason", sa.String(180), nullable=False),
        sa.Column("request_id", sa.String(128), nullable=False),
        sa.Column("key_hash", sa.String(64)),
        sa.Column("request_hash", sa.String(64)),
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
        sa.ForeignKeyConstraint(
            ["plan_id", "plan_version"],
            ["billing_plan_revisions.plan_id", "billing_plan_revisions.version"],
        ),
        sa.UniqueConstraint("actor_account_id", "key_hash", name="uq_subscription_actor_key"),
        sa.CheckConstraint("version >= 1", name="subscription_version_positive"),
        sa.CheckConstraint("plan_version >= 1", name="subscription_plan_version_positive"),
        sa.CheckConstraint("period_end > period_start", name="subscription_period_ordered"),
        sa.CheckConstraint(
            "status IN ('TRIALING','PENDING_PAYMENT','ACTIVE','PAST_DUE','CANCELED','EXPIRED')",
            name="subscription_status_valid",
        ),
    )
    op.create_index(
        "ix_billing_subscriptions_business_period",
        "billing_subscriptions",
        ["business_id", "period_start"],
    )
    op.execute(
        "ALTER TABLE billing_subscriptions ADD CONSTRAINT "
        "billing_no_overlapping_active_periods EXCLUDE USING gist "
        "(business_id WITH =, tstzrange(period_start, period_end) WITH &&) "
        "WHERE (status IN ('TRIALING','PENDING_PAYMENT','ACTIVE','PAST_DUE'))"
    )
    op.create_table(
        "billing_usage_records",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("business_id", sa.Uuid(), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("metric_code", sa.String(80), nullable=False),
        sa.Column("operation_id", sa.String(200), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_hash", sa.String(64)),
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
        sa.ForeignKeyConstraint(["account_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("business_id", "operation_id", name="uq_usage_business_operation"),
        sa.CheckConstraint("quantity >= 1", name="usage_quantity_positive"),
        sa.CheckConstraint(
            "status IN ('RESERVED','COMMITTED','FAILED')", name="usage_status_valid"
        ),
    )
    op.create_index(
        "ix_billing_usage_business_metric_window",
        "billing_usage_records",
        ["business_id", "metric_code", "period_start"],
    )


def downgrade() -> None:
    op.drop_table("billing_usage_records")
    op.drop_table("billing_subscriptions")
