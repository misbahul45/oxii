#!/usr/bin/env bash
# Diagnose the local OXII development environment. Never prints secret values.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

failures=0
warnings=0

pass() { ok "$*"; }
fail() { err "$*"; failures=$((failures + 1)); }
note() { warn "$*"; warnings=$((warnings + 1)); }
info() { printf '    %s\n' "$*"; }

version_of() {
  local cmd="$1"
  shift
  "${cmd}" "$@" 2>/dev/null | head -n 1 || true
}

log "Tooling"
if command -v bun >/dev/null 2>&1; then
  bun_version="$(bun --version 2>/dev/null || true)"
  pass "bun ${bun_version}"
  package_manager="$(grep -E '"packageManager"' "${REPO_ROOT}/package.json" | head -n 1 || true)"
  if [[ "${package_manager}" == *"bun@${bun_version%%-*}"* ]]; then
    pass "package.json packageManager matches installed bun (${package_manager})"
  else
    note "packageManager in package.json (${package_manager}) differs from installed bun ${bun_version}"
  fi
else
  fail "bun is not installed"
fi

if command -v uv >/dev/null 2>&1; then
  pass "$(uv --version 2>/dev/null || echo uv)"
else
  fail "uv is not installed"
fi

if command -v python3 >/dev/null 2>&1; then
  py_version="$(python3 --version 2>&1 || true)"
  if [[ "${py_version}" == *"3.12"* ]]; then
    pass "${py_version}"
  else
    note "System python is '${py_version}'; uv pins 3.12 via apps/api/.python-version"
  fi
else
  note "System python3 not found; uv will provide Python 3.12"
fi

if [[ "${OXII_DEV_CONTAINER:-}" == "1" ]]; then
  pass "Running inside the OXII development container"
elif command -v docker >/dev/null 2>&1; then
  pass "$(docker --version 2>/dev/null || echo docker)"
  if docker compose version >/dev/null 2>&1; then
    pass "Docker Compose $(docker compose version --short 2>/dev/null || true)"
  else
    fail "docker compose plugin is not available"
  fi
  if docker info >/dev/null 2>&1; then
    pass "Docker daemon is reachable"
  else
    fail "Docker daemon is not reachable"
  fi
else
  fail "docker is not installed"
fi

if command -v curl >/dev/null 2>&1; then
  pass "curl is available"
else
  fail "curl is required for health checks"
fi

log "Dependency lockfiles"
if [[ -f "${REPO_ROOT}/bun.lock" ]]; then
  pass "Root Bun lockfile exists (bun.lock)"
  if [[ -d "${REPO_ROOT}/node_modules" ]]; then
    pass "Root node_modules is installed"
  else
    note "node_modules missing; run 'bun install --frozen-lockfile'"
  fi
else
  note "Root bun.lock is missing; run 'bun install' to create it"
fi

if [[ -f "${REPO_ROOT}/apps/api/uv.lock" ]]; then
  pass "Python lockfile exists (apps/api/uv.lock)"
  if [[ -d "${REPO_ROOT}/apps/api/.venv" ]]; then
    pass "Python environment exists (apps/api/.venv)"
  else
    note "apps/api/.venv missing; run 'uv sync --project apps/api --frozen'"
  fi
else
  fail "apps/api/uv.lock is missing"
fi

if find "${REPO_ROOT}/apps" "${REPO_ROOT}/packages" -mindepth 2 -maxdepth 3 -name bun.lock -print -quit 2>/dev/null | grep -q .; then
  note "Duplicate nested bun.lock found; only the root bun.lock should exist"
else
  pass "No duplicate nested Bun lockfiles"
fi

log "Environment files"
if [[ -f "${REPO_ROOT}/apps/api/.env" ]]; then
  pass "apps/api/.env exists"
  app_env="$(env_file_get "${REPO_ROOT}/apps/api/.env" APP_ENV "development")"
  if [[ "${app_env}" == "production" || "${app_env}" == "preview" ]]; then
    note "apps/api/.env APP_ENV is '${app_env}'; local dev normally uses development"
  fi
  for key in INTERNAL_API_SECRET SESSION_SECRET DEMO_PASSWORD_HASH; do
    value="$(env_file_get "${REPO_ROOT}/apps/api/.env" "${key}" "")"
    if [[ -z "${value}" || "${value}" == "REPLACE_ME" ]]; then
      note "${key} is empty or still a placeholder in apps/api/.env"
    fi
  done
else
  note "apps/api/.env missing; run 'bun run setup' or 'bash scripts/env-init.sh'"
fi

if [[ -f "${REPO_ROOT}/apps/web/.env.local" ]]; then
  pass "apps/web/.env.local exists"
else
  note "apps/web/.env.local missing; run 'bun run setup' or 'bash scripts/env-init.sh'"
fi

if [[ -f "${REPO_ROOT}/.oxii-demo-credentials" ]]; then
  pass "Local demo credentials file exists (.oxii-demo-credentials)"
else
  note "No .oxii-demo-credentials file; seed/setup may still create it"
fi

log "Ports"
port_check() {
  local port="$1" label="$2" expected="$3"
  if port_in_use 127.0.0.1 "${port}"; then
    if [[ "${expected}" == "optional" ]]; then
      pass "Port ${port} (${label}) is in use"
    else
      pass "Port ${port} (${label}) is listening"
    fi
  else
    if [[ "${expected}" == "required" ]]; then
      note "Port ${port} (${label}) is not listening yet"
    else
      info "Port ${port} (${label}) is free"
    fi
  fi
}

if [[ "${OXII_DEV_CONTAINER:-}" != "1" ]]; then
  port_check 5432 "PostgreSQL" required
  port_check 6379 "Redis" required
fi
port_check 8000 "FastAPI" optional
port_check 3000 "Next.js" optional
port_check "${QSTASH_DEV_PORT:-8080}" "QStash dev server" optional

if [[ "${OXII_DEV_CONTAINER:-}" == "1" ]]; then
  if uv run --locked --project "${REPO_ROOT}/apps/api" python "${SCRIPT_DIR}/check-infra-readiness.py"; then
    pass "PostgreSQL query and Redis PING succeeded from the development container"
  else
    fail "PostgreSQL query or Redis PING failed from the development container"
  fi
elif port_in_use 127.0.0.1 5432; then
  if docker compose -f "${REPO_ROOT}/compose.yaml" ps --status running --services 2>/dev/null | grep -qx postgres; then
    health="$(docker inspect --format '{{.State.Health.Status}}' oxii-postgres 2>/dev/null || echo unknown)"
    if [[ "${health}" == "healthy" ]]; then
      pass "PostgreSQL container is healthy"
    else
      note "PostgreSQL container health is '${health}'"
    fi
  else
    note "Port 5432 is in use but the oxii-postgres container is not running"
  fi
else
  note "PostgreSQL is not listening on 127.0.0.1:5432; run 'bun run infra:up'"
fi

if [[ "${OXII_DEV_CONTAINER:-}" != "1" ]] && port_in_use 127.0.0.1 6379; then
  if docker compose -f "${REPO_ROOT}/compose.yaml" ps --status running --services 2>/dev/null | grep -qx redis; then
    if docker compose -f "${REPO_ROOT}/compose.yaml" exec -T redis redis-cli ping 2>/dev/null | grep -q PONG; then
      pass "Redis responds to PING"
    else
      note "Redis container is running but did not answer PING"
    fi
  fi
elif [[ "${OXII_DEV_CONTAINER:-}" != "1" ]]; then
  note "Redis is not listening on 127.0.0.1:6379; run 'bun run infra:up'"
fi

log "QStash / job dispatch configuration"
qstash_url="$(effective_env_get QSTASH_URL "http://127.0.0.1:8080")"
qstash_provider="$(effective_env_get JOB_DISPATCH_PROVIDER "local_test")"
if [[ "${qstash_provider}" == "local_test" ]]; then
  pass "JOB_DISPATCH_PROVIDER=local_test (explicit local fallback; dev/test only, no QStash server required)"
elif [[ "${qstash_provider}" == "qstash" ]]; then
  pass "JOB_DISPATCH_PROVIDER=qstash"
else
  note "JOB_DISPATCH_PROVIDER=${qstash_provider} (unknown provider)"
fi

if [[ "${qstash_provider}" == "qstash" ]]; then
  for key in QSTASH_TOKEN QSTASH_CURRENT_SIGNING_KEY QSTASH_NEXT_SIGNING_KEY; do
    value="$(effective_env_get "${key}" "")"
    if [[ -z "${value}" || "${value}" == "REPLACE_ME" ]]; then
      note "${key} is not configured in apps/api/.env"
    fi
  done
fi

qstash_code="$(http_status "${qstash_url}/v2/")"
if [[ "${qstash_code}" != "000" ]]; then
  pass "QStash-compatible endpoint is reachable at ${qstash_url} (HTTP ${qstash_code}); bind address not verified by this check"
elif [[ "${qstash_provider}" == "local_test" ]]; then
  info "No QStash endpoint running at ${qstash_url} (not needed for local_test)."
else
  note "No QStash endpoint reachable at ${qstash_url}."
  note "Stock qstash-cli 2.44.2 binds wildcard on host; scripts/qstash-dev.sh will not launch it directly."
  note "Use JOB_DISPATCH_PROVIDER=local_test for local dev, or run an isolated container with loopback-only publication and verified containment."
fi

log "Summary"
if (( failures > 0 )); then
  err "${failures} check(s) failed, ${warnings} warning(s)."
  exit 1
fi
if (( warnings > 0 )); then
  warn "Doctor found ${warnings} warning(s) and no failures."
else
  ok "All checks passed."
fi
