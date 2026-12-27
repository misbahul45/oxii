#!/usr/bin/env bash
set -euo pipefail

cd /workspace/apps/api
uv run --locked python -m oxii.scripts.smoke_test
