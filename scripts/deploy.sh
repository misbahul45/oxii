#!/usr/bin/env bash
# Deploy one OXII application to Vercel production after explicit confirmation.
# Usage: bun run deploy:web | bun run deploy:api
# Optional flags: --yes (skip the interactive confirmation prompt)

set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

target="${1:-}"
shift || true
assume_yes=0
for arg in "$@"; do
  case "${arg}" in
    --yes|-y) assume_yes=1 ;;
    -h|--help)
      cat <<EOF
Usage: bash scripts/deploy.sh <web|api> [--yes]

Runs a Vercel production deployment for the selected project after checking
the Vercel CLI, authentication and required project files.
EOF
      exit 0
      ;;
    *) die "Unknown argument '${arg}'." ;;
  esac
done

case "${target}" in
  web)
    project="oxii-web"
    target_dir="${REPO_ROOT}/apps/web"
    ;;
  api)
    project="oxii-api"
    target_dir="${REPO_ROOT}/apps/api"
    ;;
  *)
    die "Usage: bash scripts/deploy.sh <web|api> [--yes]"
    ;;
esac

[[ -d "${target_dir}" ]] || die "Missing ${target_dir}."

if [[ "${target}" == "web" ]]; then
  [[ -f "${target_dir}/vercel.json" ]] || die "Missing apps/web/vercel.json."
else
  [[ -f "${target_dir}/main.py" ]] || die "Missing apps/api/main.py (FastAPI entrypoint for Vercel)."
fi

if command -v vercel >/dev/null 2>&1; then
  vercel_cmd=(vercel)
elif command -v bunx >/dev/null 2>&1; then
  vercel_cmd=(bunx vercel@latest)
else
  die "Vercel CLI not found. Install it with 'bun add -g vercel' or use bunx."
fi

if ! "${vercel_cmd[@]}" whoami >/dev/null 2>&1; then
  die "Not signed in to Vercel. Run 'bunx vercel login' or export VERCEL_TOKEN and retry."
fi

log "Target: Vercel project ${project} (root directory: ${target_dir#"${REPO_ROOT}/"})"
log "This runs 'vercel deploy --prod' and creates a production deployment."

if [[ "${assume_yes}" != "1" ]]; then
  if [[ ! -t 0 ]]; then
    die "Non-interactive shell: pass --yes to confirm the production deployment."
  fi
  printf "Type 'deploy' to continue: "
  read -r answer
  [[ "${answer}" == "deploy" ]] || die "Aborted; nothing was deployed."
fi

cd "${target_dir}"
"${vercel_cmd[@]}" deploy --prod --yes
