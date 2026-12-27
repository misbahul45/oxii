#!/usr/bin/env bash
# Export the FastAPI OpenAPI schema and regenerate the Orval TypeScript client.
# Usage:
#   bash scripts/generate-api.sh            # write packages/contracts/openapi.json and generated client
#   bash scripts/generate-api.sh --verify   # fail (exit 1) if committed artifacts are out of sync

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

MODE="generate"
case "${1:-}" in
  ""|--generate)
    MODE="generate"
    ;;
  --verify|--check|verify)
    MODE="verify"
    ;;
  -h|--help)
    sed -n '2,5p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  *)
    die "Unknown option '${1}'. Use --verify or no option."
    ;;
esac

cd "${REPO_ROOT}"
require_cmd bun "Install Bun 1.4.x from https://bun.sh"
require_cmd uv "Install uv from https://docs.astral.sh/uv/"

CONTRACTS_DIR="${REPO_ROOT}/packages/contracts"
CLIENT_DIR="${REPO_ROOT}/packages/api-client"
GENERATED_DIR="${CLIENT_DIR}/src/generated"

[[ -d "${CONTRACTS_DIR}" ]] || die "packages/contracts is missing."
[[ -f "${CONTRACTS_DIR}/package.json" ]] || die "packages/contracts/package.json is missing."
[[ -d "${CLIENT_DIR}" ]] || die "packages/api-client is missing."
[[ -f "${CLIENT_DIR}/package.json" ]] || die "packages/api-client/package.json is missing."

generate_client() {
  if grep -q '"generate"[[:space:]]*:' "${CLIENT_DIR}/package.json" 2>/dev/null; then
    bun run --cwd packages/api-client generate
  elif grep -q '"orval"[[:space:]]*:' "${CLIENT_DIR}/package.json" 2>/dev/null; then
    bun run --cwd packages/api-client orval
  else
    die "packages/api-client has no 'generate' or 'orval' script."
  fi
}

if [[ "${MODE}" == "generate" ]]; then
  log "Exporting canonical OpenAPI schema to packages/contracts/openapi.json"
  bun run --cwd packages/contracts generate

  log "Generating TypeScript API client with Orval"
  generate_client

  ok "API contract generation complete."
  exit 0
fi

log "Verifying packages/contracts/openapi.json against the FastAPI schema"
bun run --cwd packages/contracts verify

work_dir="$(mktemp -d "${TMPDIR:-/tmp}/oxii-generate-api.XXXXXX")"
trap 'rm -rf "${work_dir}"' EXIT
backup_dir="${work_dir}/generated-backup"
had_generated=0
if [[ -d "${GENERATED_DIR}" ]]; then
  mkdir -p "${backup_dir}"
  cp -R "${GENERATED_DIR}/." "${backup_dir}/"
  had_generated=1
fi

restore_backup() {
  rm -rf "${GENERATED_DIR}"
  if [[ "${had_generated}" == "1" ]]; then
    mkdir -p "${GENERATED_DIR}"
    cp -R "${backup_dir}/." "${GENERATED_DIR}/"
  fi
}

log "Regenerating the API client to verify it matches the OpenAPI schema"
if ! generate_client; then
  restore_backup
  die "API client generation failed during verification."
fi

if [[ "${had_generated}" != "1" ]]; then
  err "packages/api-client/src/generated is missing."
  restore_backup
  die "Contracts are out of sync. Run 'bun run generate:api' and commit the updated artifacts."
elif [[ ! -d "${GENERATED_DIR}" ]]; then
  err "packages/api-client/src/generated was not produced."
  restore_backup
  die "Contracts are out of sync. Run 'bun run generate:api' and commit the updated artifacts."
elif ! diff -rq "${backup_dir}" "${GENERATED_DIR}" >/dev/null 2>&1; then
  err "packages/api-client/src/generated is out of sync with the OpenAPI schema:"
  diff -rq "${backup_dir}" "${GENERATED_DIR}" >&2 || true
  restore_backup
  die "Contracts are out of sync. Run 'bun run generate:api' and commit the updated artifacts."
fi

ok "OpenAPI schema and generated API client are in sync."
