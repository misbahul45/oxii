#!/usr/bin/env bash

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

cd "${REPO_ROOT}"

if [[ "${OXII_DEV_CONTAINER:-}" == "1" ]]; then
  exec uv run --locked --project "${REPO_ROOT}/apps/api" python "${REPO_ROOT}/scripts/check-infra-readiness.py"
fi

exec docker compose up -d --wait
