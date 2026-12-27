#!/usr/bin/env bash
# Aggregate quality gates without infrastructure or browser dependencies.
# Runs: lint, typecheck, unit tests, contract sync check and production build.
# Fails loudly if required workspaces (api) are missing.

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

cd "${REPO_ROOT}"

# Verify required workspaces exist
for workspace in apps/api packages/api-client packages/contracts; do
  if [[ ! -d "${REPO_ROOT}/${workspace}" ]]; then
    die "Required workspace '${workspace}' is missing. Ensure backend repair sibling has restored it before running quality gates."
  fi
done

# Also verify the api package.json exists (may be empty/minimal during backend repair)
if [[ ! -f "${REPO_ROOT}/apps/api/package.json" ]]; then
  die "Required workspace 'apps/api' is missing package.json. Ensure backend repair sibling has restored it before running quality gates."
else
  NOTE_API_MISSING=0
fi

failures=0
failed_names=()

run_gate() {
  local name="$1"
  shift
  log "check: ${name} -> $*"
  if "$@"; then
    ok "${name} passed"
  else
    err "${name} failed"
    failures=$((failures + 1))
    failed_names+=("${name}")
  fi
}

run_gate "lint" bun run lint
run_gate "typecheck" bun run typecheck
run_gate "unit tests" bun run test:unit
run_gate "API contract sync" bash "${REPO_ROOT}/scripts/generate-api.sh" --verify
run_gate "production build" bun run build

if (( failures > 0 )); then
  err "Quality gates failed (${failures}): ${failed_names[*]}"
  exit 1
fi

ok "All quality gates passed."
