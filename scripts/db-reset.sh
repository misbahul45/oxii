#!/usr/bin/env bash
# Reset the LOCAL development database and Redis cache, then migrate,
# initialize checkpoints and seed. Requires explicit confirmation.
# Never run against production or preview environments.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

cd "${REPO_ROOT}"

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  cat <<EOF
Usage: bun run db:reset

Destructive action for local development only:
  1. Drop and recreate the 'public' schema in the local oxii PostgreSQL database.
  2. Flush the local Redis database.
  3. Re-apply migrations, initialize LangGraph checkpoint tables and seed demo data.

Confirmation:
  - Interactive terminal: you must type "reset".
  - Non-interactive: set OXII_CONFIRM_DB_RESET=reset.
  - Refuses to run when APP_ENV is production or preview.
EOF
  exit 0
fi

if [[ $# -gt 0 ]]; then
  die "Unknown argument '${1}'. Run 'bun run db:reset -- --help'."
fi

app_env="$(env_file_get "${REPO_ROOT}/apps/api/.env" APP_ENV "development")"
if [[ "${app_env}" == "production" || "${app_env}" == "preview" ]]; then
  die "Refusing to reset a database with APP_ENV=${app_env}. db:reset is local development only."
fi

if [[ "${OXII_CONFIRM_DB_RESET:-}" != "reset" ]]; then
  if [[ ! -t 0 ]]; then
    die "Non-interactive shell: set OXII_CONFIRM_DB_RESET=reset to confirm the local database reset."
  fi
  printf 'This will erase all local data in PostgreSQL (schema public) and Redis (db 0).\n'
  printf "Type 'reset' to continue: "
  read -r answer
  if [[ "${answer}" != "reset" ]]; then
    die "Aborted; nothing was deleted."
  fi
fi

if ! docker compose -f "${REPO_ROOT}/compose.yaml" ps --status running --services 2>/dev/null | grep -qx postgres; then
  die "oxii-postgres container is not running. Start infrastructure with 'bun run infra:up'."
fi

log "Resetting local PostgreSQL schema"
docker compose -f "${REPO_ROOT}/compose.yaml" exec -T postgres \
  psql -v ON_ERROR_STOP=1 -U oxii -d oxii -c \
  "DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public AUTHORIZATION oxii; GRANT ALL ON SCHEMA public TO oxii;"

if docker compose -f "${REPO_ROOT}/compose.yaml" ps --status running --services 2>/dev/null | grep -qx redis; then
  log "Flushing local Redis cache"
  docker compose -f "${REPO_ROOT}/compose.yaml" exec -T redis redis-cli FLUSHDB >/dev/null
fi

log "Re-applying migrations"
bun run db:migrate

log "Re-initializing LangGraph checkpoint storage"
bun run db:checkpoint

log "Seeding development data"
bun run db:seed

ok "Local database reset complete."
