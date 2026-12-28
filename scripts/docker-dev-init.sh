#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" == "0" ]]; then
  chown -R vscode:vscode /workspace/node_modules /workspace/apps/web/node_modules /workspace/packages/api-client/node_modules /workspace/packages/contracts/node_modules /workspace/apps/api/.venv /workspace/apps/web/.next /tmp/oxii-next-dev /workspace/.turbo /workspace/apps/api/.turbo /workspace/apps/web/.turbo /workspace/apps/api/.mypy_cache /workspace/apps/api/.pytest_cache /workspace/apps/api/.ruff_cache /workspace/.e2e-next
  exec runuser -u vscode -- env HOME=/home/vscode bash "$0"
fi

cd /workspace
bun install --frozen-lockfile
uv sync --project apps/api --frozen
bash scripts/env-init.sh
cd apps/api
uv run --locked python -c 'from alembic import command; from alembic.config import Config; config = Config("alembic.ini"); config.set_main_option("sqlalchemy.url", "postgresql+psycopg://oxii:oxii_local_dev_password@postgres:5432/oxii"); command.upgrade(config, "head")'
uv run --locked python -m oxii.scripts.setup_checkpoints
uv run --locked python -m oxii.scripts.seed_demo
