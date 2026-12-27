#!/usr/bin/env bash
# Export the FastAPI OpenAPI schema to stdout without starting a server.
# Documented command: uv run --project apps/api python -m oxii.scripts.export_openapi

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

require_cmd uv "Install uv from https://docs.astral.sh/uv/"
cd "${REPO_ROOT}"
exec uv run --project apps/api python -m oxii.scripts.export_openapi
