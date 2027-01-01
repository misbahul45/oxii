import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c3e6a1d47f30"
down_revision = "b2d5f9c38e20"
branch_labels = None
depends_on = None

VALID_RISK_SQL = "risk_level IN ('low', 'medium', 'high', 'critical')"
VALID_REQUEST_STATUS_SQL = (
    "status IN ('pending', 'approved', 'rejected', 'revision_requested', 'canceled', 'expired')"
)
VALID_DECISION_SQL = "decision IN ('approved', 'rejected', 'revision_requested', 'canceled')"
VALID_CURRENCY_SQL = "currency IN ('IDR', 'USD')"
RLS_TABLES = (
    "approval_requests",
    "approval_decisions",
    "approval_idempotency_records",
)


def upgrade() -> None:
    op.create_table(
        "approval_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("summary", sa.String(length=1000), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column(
            "estimated_cost_amount",
            sa.Numeric(precision=14, scale=2),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "currency",
            sa.String(length=8),
            server_default=sa.text("'IDR'"),
            nullable=False,
        ),
        sa.Column(
            "evidence",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("payload_version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "proposed_by",
            sa.String(length=64),
            server_default=sa.text("'ai_copilot'"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "reauth_required",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("last_decision_id", sa.Uuid(), nullable=True),
        sa.Column("last_reason", sa.String(length=500), nullable=True),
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
        sa.CheckConstraint(VALID_RISK_SQL, name="ck_approval_requests_risk_level_valid"),
        sa.CheckConstraint(
            "estimated_cost_amount >= 0",
            name="ck_approval_requests_cost_non_negative",
        ),
        sa.CheckConstraint(VALID_CURRENCY_SQL, name="ck_approval_requests_currency_valid"),
        sa.CheckConstraint(
            "payload_version >= 1",
            name="ck_approval_requests_payload_version_positive",
        ),
        sa.CheckConstraint(VALID_REQUEST_STATUS_SQL, name="ck_approval_requests_status_valid"),
        sa.CheckConstraint("version >= 1", name="ck_approval_requests_version_positive"),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_approval_requests_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_approval_requests"),
    )
    op.create_index(
        "ix_approval_requests_tenant_status_created",
        "approval_requests",
        ["tenant_id", "status", "created_at"],
    )
    op.create_index(
        "ix_approval_requests_tenant_expires",
        "approval_requests",
        ["tenant_id", "expires_at"],
    )

    op.create_table(
        "approval_decisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("approval_request_id", sa.Uuid(), nullable=False),
        sa.Column("decided_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("decision", sa.String(length=24), nullable=False),
        sa.Column("payload_version", sa.Integer(), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("request_version", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("reauthenticated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("event_name", sa.String(length=96), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=False),
        sa.Column(
            "outcome_status",
            sa.String(length=32),
            server_default=sa.text("'recorded'"),
            nullable=False,
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(VALID_DECISION_SQL, name="ck_approval_decisions_decision_valid"),
        sa.CheckConstraint(
            "payload_version >= 1",
            name="ck_approval_decisions_payload_version_positive",
        ),
        sa.CheckConstraint(
            "request_version >= 1",
            name="ck_approval_decisions_request_version_positive",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_approval_decisions_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["approval_request_id"],
            ["approval_requests.id"],
            name="fk_approval_decisions_approval_request_id_approval_requests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_user_id"],
            ["users.id"],
            name="fk_approval_decisions_decided_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_approval_decisions"),
        sa.UniqueConstraint(
            "tenant_id",
            "approval_request_id",
            "request_version",
            name="uq_approval_decisions_tenant_request_version",
        ),
    )
    op.create_index(
        "ix_approval_decisions_tenant_request_decided",
        "approval_decisions",
        ["tenant_id", "approval_request_id", "decided_at"],
    )
    op.create_index(
        "ix_approval_decisions_tenant_correlation",
        "approval_decisions",
        ["tenant_id", "correlation_id"],
    )
    op.create_foreign_key(
        "fk_approval_requests_last_decision_id_approval_decisions",
        "approval_requests",
        "approval_decisions",
        ["last_decision_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "approval_idempotency_records",
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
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
            name="fk_approval_idempotency_records_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_approval_idempotency_records_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "tenant_id",
            "user_id",
            "operation",
            "idempotency_key",
            name="pk_approval_idempotency_records",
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
    op.drop_table("approval_idempotency_records")
    op.drop_constraint(
        "fk_approval_requests_last_decision_id_approval_decisions",
        "approval_requests",
        type_="foreignkey",
    )
    op.drop_index("ix_approval_decisions_tenant_correlation", table_name="approval_decisions")
    op.drop_index("ix_approval_decisions_tenant_request_decided", table_name="approval_decisions")
    op.drop_table("approval_decisions")
    op.drop_index("ix_approval_requests_tenant_expires", table_name="approval_requests")
    op.drop_index("ix_approval_requests_tenant_status_created", table_name="approval_requests")
    op.drop_table("approval_requests")
