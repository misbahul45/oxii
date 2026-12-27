#!/usr/bin/env bash
# Create local environment files from the examples without overwriting existing
# files. Generates fresh local-only secrets and a hashed demo password.
# The demo password plaintext is written only to .oxii-demo-credentials (gitignored).

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

API_ENV="${REPO_ROOT}/apps/api/.env"
API_EXAMPLE="${REPO_ROOT}/apps/api/.env.example"
WEB_ENV="${REPO_ROOT}/apps/web/.env.local"
WEB_EXAMPLE="${REPO_ROOT}/apps/web/.env.example"
CREDENTIALS_FILE="${REPO_ROOT}/.oxii-demo-credentials"

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
    return 0
  fi
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import secrets; print(secrets.token_hex(32))'
    return 0
  fi
  uv run --project "${REPO_ROOT}/apps/api" --frozen python -c 'import secrets; print(secrets.token_hex(32))'
}

replace_env_value() {
  local file="$1" key="$2" value="$3"
  local tmp
  tmp="$(mktemp)"
  awk -v key="${key}" -v value="${value}" '
    BEGIN { replaced = 0 }
    index($0, key "=") == 1 { print key "=" value; replaced = 1; next }
    { print }
    END { if (!replaced) print key "=" value }
  ' "${file}" > "${tmp}"
  mv "${tmp}" "${file}"
}

generate_demo_hash() {
  local password="$1"
  uv run --project "${REPO_ROOT}/apps/api" --frozen python - "${password}" <<'PY'
import sys
from pwdlib import PasswordHash

print(PasswordHash.recommended().hash(sys.argv[1]))
PY
}

if [[ ! -f "${API_EXAMPLE}" ]]; then
  die "Missing ${API_EXAMPLE}. It should be committed to the repository."
fi

if [[ -f "${API_ENV}" ]]; then
  log "Keeping existing ${API_ENV}"
else
  log "Creating ${API_ENV} from apps/api/.env.example with fresh local secrets"
  cp "${API_EXAMPLE}" "${API_ENV}"
  chmod 600 "${API_ENV}"

  internal_secret="$(generate_secret)"
  session_secret="$(generate_secret)"
  demo_password="$(generate_secret | cut -c1-24)"

  demo_hash="$(generate_demo_hash "${demo_password}")" \
    || die "Could not hash the local demo password. Run 'uv sync --project apps/api --frozen' first."

  replace_env_value "${API_ENV}" "INTERNAL_API_SECRET" "${internal_secret}"
  replace_env_value "${API_ENV}" "SESSION_SECRET" "${session_secret}"
  replace_env_value "${API_ENV}" "DEMO_PASSWORD_HASH" "${demo_hash}"

  umask 077
  printf 'OXII_DEMO_EMAIL=%s\nOXII_DEMO_PASSWORD=%s\n' \
    "$(env_file_get "${API_ENV}" DEMO_EMAIL "demo@oxii.local")" \
    "${demo_password}" > "${CREDENTIALS_FILE}"
  chmod 600 "${CREDENTIALS_FILE}"
  log "Local demo login saved to ${CREDENTIALS_FILE} (not tracked by git)"
fi

if [[ -f "${WEB_EXAMPLE}" && ! -f "${WEB_ENV}" ]]; then
  log "Creating ${WEB_ENV} from apps/web/.env.example"
  cp "${WEB_EXAMPLE}" "${WEB_ENV}"
  chmod 600 "${WEB_ENV}"
  internal_secret="$(env_file_get "${API_ENV}" "INTERNAL_API_SECRET" "")"
  if [[ -n "${internal_secret}" && "${internal_secret}" != "REPLACE_ME" ]]; then
    replace_env_value "${WEB_ENV}" "INTERNAL_API_SECRET" "${internal_secret}"
  fi
  replace_env_value "${WEB_ENV}" "SESSION_SECRET" "$(generate_secret)"
elif [[ -f "${WEB_ENV}" ]]; then
  log "Keeping existing ${WEB_ENV}"
fi

log "Local environment files are ready."
