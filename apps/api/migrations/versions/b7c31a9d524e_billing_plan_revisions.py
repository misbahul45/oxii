import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "b7c31a9d524e"
down_revision = "f6a8d3e21b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "billing_plan_revisions",
        sa.Column("plan_id", sa.Uuid(), primary_key=True),
        sa.Column("version", sa.Integer(), primary_key=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_account_id", sa.Uuid()),
        sa.Column("reason", sa.String(180), nullable=False),
        sa.Column("request_id", sa.String(128), nullable=False),
        sa.Column("key_hash", sa.String(64)),
        sa.Column("request_hash", sa.String(64)),
        sa.Column("snapshot", JSONB(), nullable=False),
        sa.UniqueConstraint("actor_account_id", "key_hash", name="uq_plan_actor_key"),
        sa.CheckConstraint("version >= 1", name="positive_version"),
        sa.CheckConstraint("effective_at >= recorded_at", name="valid_activation"),
    )
    op.execute(
        """
        CREATE FUNCTION billing_reject_revision_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Plan revisions are append-only';
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER billing_keep_plan_history BEFORE UPDATE OR DELETE ON billing_plan_revisions
        FOR EACH ROW EXECUTE FUNCTION billing_reject_revision_change()
        """
    )


def downgrade() -> None:
    op.drop_table("billing_plan_revisions")
    op.execute("DROP FUNCTION billing_reject_revision_change()")
