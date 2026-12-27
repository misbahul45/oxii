-- Local development bootstrap. Production migrations enable extensions
-- through Alembic where the database role has permission.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
