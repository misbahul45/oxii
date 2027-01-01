import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a1c4e8b29d10"
down_revision = "c4f9a2d81e73"
branch_labels = None
depends_on = None

VALID_STATUS_SQL = "status IN ('draft', 'active', 'superseded', 'paused')"
VALID_CURRENCY_SQL = "currency IN ('IDR', 'USD')"
RLS_TABLES = (
    "automation_policies",
    "policy_versions",
    "policy_idempotency_records",
)


def upgrade() -> None:
    op.create_table(
        "automation_policies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column(
            "policy_key",
            sa.String(length=64),
            server_default=sa.text("'spending_approval_limit'"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("active_version_id", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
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
        sa.CheckConstraint("version >= 1", name="ck_automation_policies_version_positive"),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_automation_policies_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_automation_policies_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_automation_policies"),
        sa.UniqueConstraint(
            "tenant_id",
            "policy_key",
            name="uq_automation_policies_tenant_policy_key",
        ),
    )

    op.create_table(
        "policy_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("policy_id", sa.Uuid(), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("spending_limit_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=8),
            server_default=sa.text("'IDR'"),
            nullable=False,
        ),
        sa.Column("requires_approval_above", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column(
            "max_actions_per_day",
            sa.Integer(),
            server_default=sa.text("20"),
            nullable=False,
        ),
        sa.Column(
            "emergency_stop",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("event_name", sa.String(length=96), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=False),
        sa.Column("activation_correlation_id", sa.String(length=128), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("activated_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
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
            "revision_number >= 1",
            name="ck_policy_versions_revision_number_positive",
        ),
        sa.CheckConstraint(VALID_STATUS_SQL, name="ck_policy_versions_status_valid"),
        sa.CheckConstraint(
            "spending_limit_amount >= 0",
            name="ck_policy_versions_spending_limit_non_negative",
        ),
        sa.CheckConstraint(VALID_CURRENCY_SQL, name="ck_policy_versions_currency_valid"),
        sa.CheckConstraint(
            "requires_approval_above >= 0",
            name="ck_policy_versions_approval_threshold_non_negative",
        ),
        sa.CheckConstraint(
            "requires_approval_above <= spending_limit_amount",
            name="ck_policy_versions_approval_within_limit",
        ),
        sa.CheckConstraint(
            "max_actions_per_day >= 1",
            name="ck_policy_versions_max_actions_positive",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_policy_versions_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["policy_id"],
            ["automation_policies.id"],
            name="fk_policy_versions_policy_id_automation_policies",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name="fk_policy_versions_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["activated_by_user_id"],
            ["users.id"],
            name="fk_policy_versions_activated_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_policy_versions"),
        sa.UniqueConstraint(
            "tenant_id",
            "policy_id",
            "revision_number",
            name="uq_policy_versions_tenant_policy_revision",
        ),
    )
    op.create_index(
        "uq_policy_versions_single_active",
        "policy_versions",
        ["tenant_id", "policy_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_policy_versions_tenant_policy_created",
        "policy_versions",
        ["tenant_id", "policy_id", "created_at"],
    )
    op.create_index(
        "ix_policy_versions_tenant_correlation",
        "policy_versions",
        ["tenant_id", "correlation_id"],
    )
    op.create_index(
        "ix_policy_versions_tenant_activation_correlation",
        "policy_versions",
        ["tenant_id", "activation_correlation_id"],
    )
    op.create_foreign_key(
        "fk_automation_policies_active_version_id_policy_versions",
        "automation_policies",
        "policy_versions",
        ["active_version_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "policy_idempotency_records",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("operation", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=False),
        sa.Column("response_body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_policy_idempotency_records_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "tenant_id",
            "operation",
            "idempotency_key",
            name="pk_policy_idempotency_records",
        ),
    )

    for table in RLS_TABLES:
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f'CREATE POLICY tenant_isolation ON "{table}" '
            "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
        )


def downgrade() -> None:
    for table in reversed(RLS_TABLES):
        op.execute(f'DROP POLICY tenant_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
    op.drop_table("policy_idempotency_records")
    op.drop_constraint(
        "fk_automation_policies_active_version_id_policy_versions",
        "automation_policies",
        type_="foreignkey",
    )
    op.drop_index(
        "ix_policy_versions_tenant_activation_correlation",
        table_name="policy_versions",
    )
    op.drop_index("ix_policy_versions_tenant_correlation", table_name="policy_versions")
    op.drop_index("ix_policy_versions_tenant_policy_created", table_name="policy_versions")
    op.drop_index("uq_policy_versions_single_active", table_name="policy_versions")
    op.drop_table("policy_versions")
    op.drop_table("automation_policies")
