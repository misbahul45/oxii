#!/usr/bin/env bash
# One-command local setup for OXII. Safe to re-run; never overwrites existing env files.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

cd "${REPO_ROOT}"

log "Checking required tools"
require_cmd bun "Install Bun 1.4.x from https://bun.sh"
require_cmd uv "Install uv from https://docs.astral.sh/uv/"
require_cmd docker "Install Docker Desktop or Docker Engine with the Compose plugin."
require_cmd curl "Install curl."
if ! docker compose version >/dev/null 2>&1; then
  die "Docker Compose (v2 plugin) is required."
fi
if ! docker info >/dev/null 2>&1; then
  die "Docker daemon is not running."
fi

log "Installing JavaScript workspace dependencies"
if [[ -f "${REPO_ROOT}/bun.lock" ]]; then
  bun install --frozen-lockfile
else
  bun install
fi

log "Synchronizing Python dependencies"
uv sync --project apps/api --frozen

log "Preparing local environment files"
bash "${REPO_ROOT}/scripts/env-init.sh"

log "Starting local infrastructure (PostgreSQL + Redis)"
docker compose up -d --wait

log "Waiting for PostgreSQL and Redis to become healthy"
for _ in $(seq 1 30); do
  pg_health="$(docker inspect --format '{{.State.Health.Status}}' oxii-postgres 2>/dev/null || echo unknown)"
  redis_health="$(docker inspect --format '{{.State.Health.Status}}' oxii-redis 2>/dev/null || echo unknown)"
  if [[ "${pg_health}" == "healthy" && "${redis_health}" == "healthy" ]]; then
    break
  fi
  sleep 1
done
[[ "$(docker inspect --format '{{.State.Health.Status}}' oxii-postgres 2>/dev/null || true)" == "healthy" ]] \
  || die "PostgreSQL did not become healthy. Inspect with 'docker compose logs postgres'."
[[ "$(docker inspect --format '{{.State.Health.Status}}' oxii-redis 2>/dev/null || true)" == "healthy" ]] \
  || die "Redis did not become healthy. Inspect with 'docker compose logs redis'."

log "Applying database migrations"
bun run db:migrate

log "Initializing LangGraph checkpoint storage"
bun run db:checkpoint

log "Seeding development data"
bun run db:seed

log "Generating OpenAPI schema and TypeScript API client"
bun run generate:api

if [[ -f "${REPO_ROOT}/.oxii-demo-credentials" ]]; then
  log "Local demo login is stored in .oxii-demo-credentials (gitignored)."
fi

log "Setup complete."
cat <<EOF
Next steps:
  bun run dev        # start FastAPI (127.0.0.1:8000) and Next.js (127.0.0.1:3000); uses local_test fallback unless a safe QStash endpoint is already running
  bun run dev:qstash # check QStash status / show safe local_test fallback (does NOT launch stock host binary)
  bun run doctor     # re-check local prerequisites at any time
EOF
