#!/usr/bin/env bash
# Start the local OXII development stack: QStash dev server (if not already
# running), FastAPI and Next.js. Stops owned child processes cleanly on exit.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

cd "${REPO_ROOT}"

if [[ ! -f "${REPO_ROOT}/apps/api/.env" || ( -f "${REPO_ROOT}/apps/web/.env.example" && ! -f "${REPO_ROOT}/apps/web/.env.local" ) ]]; then
  log "Local environment files are missing; creating them with scripts/env-init.sh"
  bash "${REPO_ROOT}/scripts/env-init.sh"
fi

if [[ ! -d "${REPO_ROOT}/apps/web" ]]; then
  die "apps/web does not exist; cannot start the frontend."
fi
if [[ ! -f "${REPO_ROOT}/apps/api/package.json" ]]; then
  die "apps/api/package.json is missing; the backend task wrapper is required."
fi

if ! port_in_use 127.0.0.1 5432; then
  die "PostgreSQL is not reachable on 127.0.0.1:5432. Run 'bun run infra:up' first."
fi
if ! port_in_use 127.0.0.1 6379; then
  die "Redis is not reachable on 127.0.0.1:6379. Run 'bun run infra:up' first."
fi

if port_in_use 127.0.0.1 8000; then
  die "Port 8000 is already in use. Stop the existing process before running 'bun run dev'."
fi
if port_in_use 127.0.0.1 3000; then
  die "Port 3000 is already in use. Stop the existing process before running 'bun run dev'."
fi

qstash_pid=""
api_pid=""
web_pid=""
qstash_log=""

kill_tree() {
  local pid="$1"
  [[ -n "${pid}" ]] || return 0
  kill -0 "${pid}" 2>/dev/null || return 0
  if command -v pgrep >/dev/null 2>&1; then
    local child
    for child in $(pgrep -P "${pid}" 2>/dev/null || true); do
      kill_tree "${child}"
    done
  fi
  kill -TERM "${pid}" 2>/dev/null || true
}

cleanup() {
  local exit_code=$?
  trap - EXIT INT TERM
  if [[ -n "${web_pid}" || -n "${api_pid}" || -n "${qstash_pid}" ]]; then
    log "Stopping development processes..."
    kill_tree "${web_pid}"
    kill_tree "${api_pid}"
    kill_tree "${qstash_pid}"
    wait "${web_pid}" 2>/dev/null || true
    wait "${api_pid}" 2>/dev/null || true
    wait "${qstash_pid}" 2>/dev/null || true
  fi
  if [[ -n "${qstash_log}" && -f "${qstash_log}" ]]; then
    rm -f "${qstash_log}"
  fi
  exit "${exit_code}"
}
trap cleanup EXIT INT TERM

dispatch_provider="$(env_file_get "${REPO_ROOT}/apps/api/.env" "JOB_DISPATCH_PROVIDER" "local_test")"
if [[ "${dispatch_provider}" == "local_test" ]]; then
  log "JOB_DISPATCH_PROVIDER=local_test; skipping QStash dev server (development/test fallback, no host binary launch)"
elif qstash_running; then
  log "QStash development server already running on http://127.0.0.1:${QSTASH_DEV_PORT:-8080} (left running on exit)"
else
  qstash_log="$(mktemp "${TMPDIR:-/tmp}/oxii-qstash-dev.XXXXXX.log")"
  log "Checking QStash development server (provider=${dispatch_provider})"
  if bash "${REPO_ROOT}/scripts/qstash-dev.sh" >"${qstash_log}" 2>&1; then
    if qstash_running; then
      log "QStash endpoint is reachable (left running on exit)"
    else
      sed -n '1,80p' "${qstash_log}" >&2 || true
      die "qstash-dev.sh reported success but no QStash endpoint is reachable on 127.0.0.1:${QSTASH_DEV_PORT:-8080}."
    fi
  else
    sed -n '1,80p' "${qstash_log}" >&2 || true
    die "QStash dev server was not started. See log above."
  fi
fi

log "Starting FastAPI on http://127.0.0.1:8000"
(cd "${REPO_ROOT}/apps/api" && exec bun run dev) &
api_pid=$!

log "Starting Next.js on http://127.0.0.1:3000"
(cd "${REPO_ROOT}/apps/web" && exec bun run dev) &
web_pid=$!

log "Development stack started. Press Ctrl-C to stop."
api_url="$(api_base_url)"
web_url="$(web_base_url)"
if wait_for_http "${api_url}/health" 90 "FastAPI"; then
  ok "FastAPI ready at ${api_url} (docs: ${api_url}/docs)"
else
  warn "FastAPI did not report healthy within 90s; check the logs above."
fi
if wait_for_http "${web_url}" 90 "Next.js"; then
  ok "Next.js ready at ${web_url}"
else
  warn "Next.js did not respond within 90s; check the logs above."
fi

while true; do
  if ! kill -0 "${api_pid}" 2>/dev/null; then
    wait "${api_pid}" || true
    die "FastAPI exited unexpectedly."
  fi
  if ! kill -0 "${web_pid}" 2>/dev/null; then
    wait "${web_pid}" || true
    die "Next.js exited unexpectedly."
  fi
  if [[ -n "${qstash_pid}" ]] && ! kill -0 "${qstash_pid}" 2>/dev/null; then
    wait "${qstash_pid}" || true
    die "QStash development server exited unexpectedly."
  fi
  sleep 1
done
