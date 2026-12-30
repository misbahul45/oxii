import sqlalchemy as sa
from alembic import op

revision = "d17e59a1f4b8"
down_revision = "c8e4a1f39b12"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_workspace_knowledge_revision_text",
        "workspace_records",
        [sa.text("to_tsvector('simple'::regconfig, payload ->> 'content')")],
        postgresql_using="gin",
        postgresql_where=sa.text("kind = 'revision'"),
    )


def downgrade() -> None:
    op.drop_index("ix_workspace_knowledge_revision_text", table_name="workspace_records")
