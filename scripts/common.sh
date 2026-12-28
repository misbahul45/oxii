#!/usr/bin/env bash
# Shared helpers for OXII developer scripts. Source this file; do not execute it.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
export OXII_REPO_ROOT="${REPO_ROOT}"

if [[ -t 1 ]] && [[ "${NO_COLOR:-}" == "" ]]; then
  C_BLUE=$'\033[1;34m'
  C_GREEN=$'\033[1;32m'
  C_YELLOW=$'\033[1;33m'
  C_RED=$'\033[1;31m'
  C_RESET=$'\033[0m'
else
  C_BLUE=""
  C_GREEN=""
  C_YELLOW=""
  C_RED=""
  C_RESET=""
fi

log() {
  printf '%s==>%s %s\n' "${C_BLUE}" "${C_RESET}" "$*"
}

ok() {
  printf '%s  ok%s %s\n' "${C_GREEN}" "${C_RESET}" "$*"
}

warn() {
  printf '%s warn%s %s\n' "${C_YELLOW}" "${C_RESET}" "$*" >&2
}

err() {
  printf '%sfail%s %s\n' "${C_RED}" "${C_RESET}" "$*" >&2
}

die() {
  err "$*"
  exit 1
}

require_cmd() {
  local name="$1"
  local hint="${2:-Install it and re-run this command.}"
  if ! command -v "${name}" >/dev/null 2>&1; then
    die "Required command '${name}' was not found. ${hint}"
  fi
}

# Read KEY=VALUE from an env file without sourcing it (values may contain JSON,
# quotes or shell metacharacters). Does not echo secrets unless the caller does.
env_file_get() {
  local file="$1" key="$2" default_value="${3:-}"
  local line=""
  if [[ -f "${file}" ]]; then
    line="$(grep -E "^[[:space:]]*${key}=" "${file}" 2>/dev/null | tail -n 1 || true)"
  fi
  if [[ -z "${line}" ]]; then
    printf '%s' "${default_value}"
    return 0
  fi
  line="${line#*=}"
  line="${line%$'\r'}"
  # Strip matching single or double quotes around a simple value.
  if [[ "${line}" =~ ^\"(.*)\"$ ]]; then
    line="${BASH_REMATCH[1]}"
  elif [[ "${line}" =~ ^\'(.*)\'$ ]]; then
    line="${BASH_REMATCH[1]}"
  fi
  printf '%s' "${line}"
}

effective_env_get() {
  local key="$1" default_value="${2:-}" value=""
  value="${!key:-}"
  if [[ -n "${value}" ]]; then
    printf '%s' "${value}"
  else
    env_file_get "${REPO_ROOT}/apps/api/.env" "${key}" "${default_value}"
  fi
}

api_base_url() {
  env_file_get "${REPO_ROOT}/apps/api/.env" "API_BASE_URL" "http://127.0.0.1:8000"
}

web_base_url() {
  env_file_get "${REPO_ROOT}/apps/api/.env" "WEB_BASE_URL" "http://127.0.0.1:3000"
}

# Returns 0 when something is listening on host:port.
port_in_use() {
  local host="$1" port="$2"
  if command -v nc >/dev/null 2>&1; then
    nc -z -w 1 "${host}" "${port}" >/dev/null 2>&1
    return $?
  fi
  if command -v python3 >/dev/null 2>&1; then
    python3 - "${host}" "${port}" <<'PY' >/dev/null 2>&1
import socket, sys
s = socket.socket()
s.settimeout(1)
try:
    s.connect((sys.argv[1], int(sys.argv[2])))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
    return $?
  fi
  (exec 3<>"/dev/tcp/${host}/${port}") >/dev/null 2>&1
}

# HTTP status code for a URL, or "000" when unreachable.
http_status() {
  local url="$1"
  local code
  code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 5 "${url}" 2>/dev/null || true)"
  if [[ -z "${code}" ]]; then
    code="000"
  fi
  printf '%s' "${code}"
}

wait_for_http() {
  local url="$1" timeout="${2:-60}" label="${3:-$1}"
  local waited=0
  while (( waited < timeout )); do
    local code
    code="$(http_status "${url}")"
    if [[ "${code}" != "000" && "${code}" -lt 500 ]]; then
      return 0
    fi
    sleep 1
    waited=$((waited + 1))
  done
  return 1
}

qstash_bin() {
  if [[ -n "${QSTASH_BIN:-}" && -x "${QSTASH_BIN}" ]]; then
    printf '%s' "${QSTASH_BIN}"
    return 0
  fi
  local cache_dir="${XDG_CACHE_HOME:-${HOME}/.cache}/oxii"
  if [[ -x "${cache_dir}/qstash" ]]; then
    printf '%s' "${cache_dir}/qstash"
    return 0
  fi
  if command -v qstash-cli >/dev/null 2>&1; then
    command -v qstash-cli
    return 0
  fi
  if command -v qstash >/dev/null 2>&1; then
    command -v qstash
    return 0
  fi
  return 1
}

qstash_running() {
  local port="${QSTASH_DEV_PORT:-8080}"
  local code
  code="$(http_status "http://127.0.0.1:${port}/v2/")"
  [[ "${code}" != "000" ]]
}
