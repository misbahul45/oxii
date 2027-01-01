import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d338ac110001"
down_revision = "d30000000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "support_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("requester_user_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("incident_code", sa.String(length=64), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("attachments", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("redacted_summary", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint("status IN ('new','open','closed')", name="ck_support_requests_status_valid"),
        sa.CheckConstraint("version >= 1", name="ck_support_requests_version_positive"),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_support_requests_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requester_user_id"],
            ["users.id"],
            name="fk_support_requests_requester_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_support_requests"),
        sa.UniqueConstraint(
            "tenant_id", "id", name="uq_support_requests_identity"
        ),
        sa.UniqueConstraint(
            "incident_code", name="uq_support_requests_incident_code"
        ),
    )
    op.create_index(
        "ix_support_requests_tenant_status_opened",
        "support_requests",
        ["tenant_id", "status", "opened_at"],
    )
    op.create_index(
        "ix_support_requests_tenant_requester",
        "support_requests",
        ["tenant_id", "requester_user_id"],
    )

    op.create_table(
        "support_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("author_user_id", sa.Uuid(), nullable=False),
        sa.Column("author_role", sa.String(length=16), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("attachments", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "author_role IN ('USER','ADMIN')", name="ck_support_messages_author_role_valid"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_support_messages_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "request_id"],
            ["support_requests.tenant_id", "support_requests.id"],
            name="fk_support_messages_request_support_requests",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["author_user_id"],
            ["users.id"],
            name="fk_support_messages_author_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_support_messages"),
    )
    op.create_index(
        "ix_support_messages_tenant_request_created",
        "support_messages",
        ["tenant_id", "request_id", "created_at"],
    )

    op.create_table(
        "support_idempotency_records",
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
            name="fk_support_idempotency_records_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "tenant_id", "operation", "idempotency_key", name="pk_support_idempotency_records"
        ),
    )

    op.create_table(
        "support_grants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("support_actor_id", sa.Uuid(), nullable=True),
        sa.Column("subject_user_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("owner_approval", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decided_by_user_id", sa.Uuid(), nullable=True),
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
            "status IN ('requested','granted','revoked')", name="ck_support_grants_status_valid"
        ),
        sa.CheckConstraint(
            "support_actor_id IS NULL OR support_actor_id <> subject_user_id",
            name="ck_support_grants_actor_not_subject",
        ),
        sa.CheckConstraint(
            "(status = 'granted' AND expires_at IS NOT NULL AND revoked_at IS NULL) "
            "OR (status = 'requested' AND expires_at IS NULL AND revoked_at IS NULL) "
            "OR (status = 'revoked' AND revoked_at IS NOT NULL)",
            name="ck_support_grants_lifecycle",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_support_grants_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["support_actor_id"],
            ["users.id"],
            name="fk_support_grants_support_actor_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["subject_user_id"],
            ["users.id"],
            name="fk_support_grants_subject_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_user_id"],
            ["users.id"],
            name="fk_support_grants_decided_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_support_grants"),
        sa.UniqueConstraint("request_id", name="uq_support_grants_request_id"),
    )
    op.create_index(
        "ix_support_grants_subject_expires",
        "support_grants",
        ["subject_user_id", "expires_at"],
    )
    op.create_index(
        "ix_support_grants_tenant_status",
        "support_grants",
        ["tenant_id", "status"],
    )
    op.create_index(
        "ix_support_grants_actor_status",
        "support_grants",
        ["support_actor_id", "status"],
    )

    op.create_table(
        "administrative_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("target_type", sa.String(length=100), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "occurred_at",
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
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_administrative_actions_actor_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_administrative_actions"),
    )
    op.create_index(
        "ix_administrative_actions_target",
        "administrative_actions",
        ["target_type", "target_id", "occurred_at"],
    )
    op.create_index(
        "ix_administrative_actions_actor",
        "administrative_actions",
        ["actor_user_id", "occurred_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_administrative_actions_actor", table_name="administrative_actions")
    op.drop_index("ix_administrative_actions_target", table_name="administrative_actions")
    op.drop_table("administrative_actions")
    op.drop_index("ix_support_grants_actor_status", table_name="support_grants")
    op.drop_index("ix_support_grants_tenant_status", table_name="support_grants")
    op.drop_index("ix_support_grants_subject_expires", table_name="support_grants")
    op.drop_table("support_grants")
    op.drop_table("support_idempotency_records")
    op.drop_index("ix_support_messages_tenant_request_created", table_name="support_messages")
    op.drop_table("support_messages")
    op.drop_index("ix_support_requests_tenant_requester", table_name="support_requests")
    op.drop_index("ix_support_requests_tenant_status_opened", table_name="support_requests")
    op.drop_table("support_requests")
