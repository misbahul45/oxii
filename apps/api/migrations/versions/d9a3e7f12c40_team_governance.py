import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d9a3e7f12c40"
down_revision = "d17e59a1f4b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "team_invitations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            sa.Uuid(),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("role", sa.String(64), nullable=False),
        sa.Column(
            "permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column(
            "invited_by_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "accepted_by_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("token_hash", name="uq_team_invitations_token_hash"),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'revoked', 'expired')",
            name="ck_team_invitations_status_valid",
        ),
        sa.CheckConstraint(
            "role IN ('admin', 'manager', 'staff', 'approver', 'viewer')",
            name="ck_team_invitations_role_valid",
        ),
    )
    op.create_index(
        "ix_team_invitations_tenant_id_status", "team_invitations", ["tenant_id", "status"]
    )
    op.create_index("ix_team_invitations_expires_at", "team_invitations", ["expires_at"])
    op.create_index(
        "uq_team_invitations_pending_tenant_email",
        "team_invitations",
        ["tenant_id", "email"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )

    op.create_table(
        "team_role_permissions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "tenant_id",
            sa.Uuid(),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(64), nullable=False),
        sa.Column("permission", sa.String(100), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_by_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "role",
            "permission",
            name="uq_team_role_permissions_tenant_role_perm",
        ),
        sa.CheckConstraint(
            "role IN ('admin', 'manager', 'staff', 'approver', 'viewer')",
            name="ck_team_role_permissions_role_valid",
        ),
    )
    op.create_index(
        "ix_team_role_permissions_tenant_id_role",
        "team_role_permissions",
        ["tenant_id", "role"],
    )

    op.create_table(
        "team_idempotency_records",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "actor_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(200), nullable=False),
        sa.Column("operation", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=False),
        sa.Column("response_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "actor_user_id",
            "idempotency_key",
            name="uq_team_idempotency_actor_key",
        ),
    )
    op.create_index(
        "ix_team_idempotency_records_expires_at",
        "team_idempotency_records",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_team_idempotency_records_expires_at",
        table_name="team_idempotency_records",
    )
    op.drop_table("team_idempotency_records")
    op.drop_index(
        "ix_team_role_permissions_tenant_id_role",
        table_name="team_role_permissions",
    )
    op.drop_table("team_role_permissions")
    op.drop_index(
        "uq_team_invitations_pending_tenant_email",
        table_name="team_invitations",
    )
    op.drop_index("ix_team_invitations_expires_at", table_name="team_invitations")
    op.drop_index("ix_team_invitations_tenant_id_status", table_name="team_invitations")
    op.drop_table("team_invitations")
