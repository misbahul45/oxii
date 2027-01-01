import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "d59a7314c8ef"
down_revision = "c4f9a2d81e73"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "billing_subscriptions",
        sa.Column("cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "billing_subscription_commands",
        sa.Column("business_id", sa.Uuid(), sa.ForeignKey("tenants.id"), primary_key=True),
        sa.Column("actor_account_id", sa.Uuid(), primary_key=True),
        sa.Column("key_hash", sa.String(64), primary_key=True),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("request_id", sa.String(128), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("response", JSONB(), nullable=False),
    )
    op.create_index(
        "ix_billing_commands_recent",
        "billing_subscription_commands",
        ["business_id", "recorded_at"],
    )
    op.execute("ALTER TABLE billing_subscription_commands ENABLE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_isolation ON billing_subscription_commands "
        "USING (business_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
    )
    op.execute(
        """
        CREATE FUNCTION billing_keep_commands() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Subscription commands are append-only';
        END
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER billing_command_history BEFORE UPDATE OR DELETE OR TRUNCATE "
        "ON billing_subscription_commands FOR EACH STATEMENT "
        "EXECUTE FUNCTION billing_keep_commands()"
    )


def downgrade() -> None:
    op.drop_table("billing_subscription_commands")
    op.execute("DROP FUNCTION billing_keep_commands()")
    op.drop_column("billing_subscriptions", "cancel_at_period_end")
