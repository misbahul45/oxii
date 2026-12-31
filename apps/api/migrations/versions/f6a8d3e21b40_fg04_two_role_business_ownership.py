import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f6a8d3e21b40"
down_revision = "e4b7c2d91f30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "business_ownerships",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "ownership_status",
            sa.String(length=32),
            server_default="verified",
            nullable=False,
        ),
        sa.Column(
            "onboarding_status",
            sa.String(length=32),
            server_default="CONFIRMED",
            nullable=False,
        ),
        sa.Column(
            "business_category",
            sa.String(length=120),
            server_default="retail",
            nullable=False,
        ),
        sa.Column("location", sa.String(length=200), nullable=True),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("target_monthly_revenue", sa.String(length=64), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "verified_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "ownership_status IN ('verified', 'quarantined')",
            name="ck_business_ownerships_ownership_status_valid",
        ),
        sa.CheckConstraint(
            "onboarding_status IN ('NOT_STARTED', 'IN_PROGRESS', 'CONFIRMED')",
            name="ck_business_ownerships_onboarding_status_valid",
        ),
        sa.CheckConstraint("version >= 1", name="ck_business_ownerships_version_positive"),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            name="fk_business_ownerships_owner_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_business_ownerships_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("tenant_id", name="pk_business_ownerships"),
        sa.UniqueConstraint("owner_user_id", name="uq_business_ownerships_owner_user_id"),
    )
    op.create_index(
        "ix_business_ownerships_status",
        "business_ownerships",
        ["ownership_status"],
    )

    op.create_table(
        "business_ownership_conflicts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("conflict_type", sa.String(length=64), nullable=False),
        sa.Column(
            "candidate_tenant_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="quarantined",
            nullable=False,
        ),
        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "conflict_type IN ("
            "'multi_business_owner', "
            "'multi_owner_tenant', "
            "'former_staff_unpromoted', "
            "'ambiguous_ownership'"
            ")",
            name="ck_business_ownership_conflicts_conflict_type_valid",
        ),
        sa.CheckConstraint(
            "status IN ('quarantined', 'resolved')",
            name="ck_business_ownership_conflicts_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_business_ownership_conflicts_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_business_ownership_conflicts"),
    )
    op.create_index(
        "ix_business_ownership_conflicts_user_status",
        "business_ownership_conflicts",
        ["user_id", "status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_business_ownership_conflicts_user_status",
        table_name="business_ownership_conflicts",
    )
    op.drop_table("business_ownership_conflicts")
    op.drop_index("ix_business_ownerships_status", table_name="business_ownerships")
    op.drop_table("business_ownerships")
