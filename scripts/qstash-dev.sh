#!/usr/bin/env bash
# QStash local-development entry point.
#
# This script intentionally does NOT launch the official QStash CLI binary on
# the host. Verified stock qstash-cli 2.44.2 binds its HTTP listener to
# 0.0.0.0 (wildcard), and a localhost TCP/HTTP probe does not prove loopback-only
# binding. Launching it directly on the host would violate OXII's local
# loopback-only scope requirement.
#
# Safe local default: use JOB_DISPATCH_PROVIDER=local_test (development/test
# only; rejected by production/preview settings validation). The local_test
# transport uses the same signed internal receiver path without exposing a
# QStash dev server.
#
# If you need a real QStash dev server, run it in an isolated container with
# proven loopback-only publication (e.g. publish 127.0.0.1:8080:8080 only) and
# live evidence of containment before relying on it. This script does not start
# that container automatically because it cannot prove network namespace
# containment from this host-side script alone.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

PORT="${QSTASH_DEV_PORT:-8080}"
QSTASH_URL="http://127.0.0.1:${PORT}"

# If a QStash-compatible server is already reachable on loopback, do not start
# anything. We only report reachability; we do not claim bind address ownership.
qstash_code="$(http_status "${QSTASH_URL}/v2/")"
if [[ "${qstash_code}" != "000" ]]; then
  log "QStash-compatible endpoint is already reachable at ${QSTASH_URL}/v2/ (HTTP ${qstash_code})."
  log "Leaving the existing server running. This script did not verify its bind address."
  exit 0
fi

provider="$(env_file_get "${REPO_ROOT}/apps/api/.env" "JOB_DISPATCH_PROVIDER" "local_test")"

if [[ "${provider}" == "local_test" ]]; then
  log "JOB_DISPATCH_PROVIDER=local_test is selected."
  log "No QStash dev server is required. OXII will use the local_test transport"
  log "(development/test only; rejected in production/preview by settings validation)."
  log "To use a real QStash dev server instead, set JOB_DISPATCH_PROVIDER=qstash and"
  log "run an isolated container with loopback-only publication and verified containment."
  exit 0
fi

err "QStash dev server is not running at ${QSTASH_URL} and JOB_DISPATCH_PROVIDER=${provider}."
err "Refusing to launch the official QStash CLI binary on the host."
err "Reason: verified stock qstash-cli 2.44.2 binds 0.0.0.0 (wildcard). A localhost"
err "TCP/HTTP probe does not prove loopback-only binding, and this script cannot prove"
err "host network namespace containment for a directly launched binary."
err ""
err "Explicit safe fallback (local development):"
err "  1. Set JOB_DISPATCH_PROVIDER=local_test in apps/api/.env"
err "  2. Re-run 'bun run dev' (no QStash dev server needed)"
err ""
err "The local_test transport uses the signed internal receiver path and is accepted"
err "only in development/test. Production/preview reject it at settings validation."
err ""
err "If you need a real QStash dev server, run it manually in an isolated container"
err "with loopback-only publication (127.0.0.1:${PORT}:${PORT}) and capture live evidence"
err "that the published port is loopback-only before using it. Do not launch the stock"
err "host binary directly."
exit 1
