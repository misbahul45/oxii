import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e4b7c2d91f30"
down_revision = "d9a3e7f12c40"
branch_labels = None
depends_on = None

VALID_PURPOSE_SQL = (
    "purpose IN ("
    "'optional_analytics', "
    "'optional_product_telemetry', "
    "'optional_marketing_insights', "
    "'optional_ai_processing', "
    "'optional_ai_training'"
    ")"
)
VALID_DECISION_SQL = "decision IN ('granted', 'revoked')"
WITHDRAWN_CONSISTENCY_SQL = (
    "(decision = 'revoked' AND withdrawn_at IS NOT NULL) "
    "OR (decision = 'granted' AND withdrawn_at IS NULL)"
)


def upgrade() -> None:
    op.create_table(
        "consent_states",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=64), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("last_record_id", sa.Uuid(), nullable=True),
        sa.Column("decided_by_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "decided_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint(VALID_PURPOSE_SQL, name="ck_consent_states_purpose_valid"),
        sa.CheckConstraint(VALID_DECISION_SQL, name="ck_consent_states_decision_valid"),
        sa.CheckConstraint("version >= 1", name="ck_consent_states_version_positive"),
        sa.CheckConstraint(
            WITHDRAWN_CONSISTENCY_SQL,
            name="ck_consent_states_withdrawn_consistency",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_user_id"],
            ["users.id"],
            name="fk_consent_states_decided_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_consent_states_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("tenant_id", "purpose", name="pk_consent_states"),
    )

    op.create_table(
        "consent_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=64), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("event_name", sa.String(length=96), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=False),
        sa.Column(
            "decided_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint(VALID_PURPOSE_SQL, name="ck_consent_records_purpose_valid"),
        sa.CheckConstraint(VALID_DECISION_SQL, name="ck_consent_records_decision_valid"),
        sa.CheckConstraint("version >= 1", name="ck_consent_records_version_positive"),
        sa.CheckConstraint(
            WITHDRAWN_CONSISTENCY_SQL,
            name="ck_consent_records_withdrawn_consistency",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_consent_records_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_consent_records_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_consent_records"),
        sa.UniqueConstraint(
            "tenant_id",
            "purpose",
            "version",
            name="uq_consent_records_tenant_purpose_version",
        ),
    )
    op.create_index(
        "ix_consent_records_tenant_user_purpose_decided",
        "consent_records",
        ["tenant_id", "user_id", "purpose", "decided_at"],
    )
    op.create_index(
        "ix_consent_records_tenant_decided",
        "consent_records",
        ["tenant_id", "decided_at"],
    )
    op.create_index(
        "ix_consent_records_tenant_correlation",
        "consent_records",
        ["tenant_id", "correlation_id"],
    )

    op.create_table(
        "consent_idempotency_records",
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
            name="fk_consent_idempotency_records_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "tenant_id",
            "operation",
            "idempotency_key",
            name="pk_consent_idempotency_records",
        ),
    )


def downgrade() -> None:
    op.drop_table("consent_idempotency_records")
    op.drop_index("ix_consent_records_tenant_correlation", table_name="consent_records")
    op.drop_index("ix_consent_records_tenant_decided", table_name="consent_records")
    op.drop_index("ix_consent_records_tenant_user_purpose_decided", table_name="consent_records")
    op.drop_table("consent_records")
    op.drop_table("consent_states")
