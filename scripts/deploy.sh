#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

case "${1:-}" in
  -h|--help)
    echo "Usage: bun run deploy [--prod]"
    exit 0
    ;;
  --prod|"") ;;
  *) die "Usage: bun run deploy [--prod]." ;;
esac
(( $# <= 1 )) || die "Usage: bun run deploy [--prod]."

cd "${REPO_ROOT}"
[[ -f vercel.json && -f apps/web/package.json && -f apps/api/main.py ]] ||
  die "Run deployment from a checkout containing both OXII services."
[[ -f .vercel/project.json ]] || die "Link the repository root to the oxii project first."

linked_project="$(bun -e 'const project = await Bun.file(".vercel/project.json").json(); console.log(project.projectName ?? "");')"
[[ "${linked_project}" == "oxii" ]] || die "The repository root must be linked to the oxii project."

if command -v vercel >/dev/null 2>&1; then
  vercel_cmd=(vercel)
else
  vercel_cmd=(bun x vercel@69.2.0)
fi

if [[ "${1:-}" == "--prod" ]]; then
  [[ -t 0 ]] || die "Production deployment requires interactive confirmation."
  read -r -p "Type 'deploy oxii' to deploy to production: " confirmation
  [[ "${confirmation}" == "deploy oxii" ]] || die "Deployment cancelled."
  exec "${vercel_cmd[@]}" deploy --prod
fi

exec "${vercel_cmd[@]}" deploy
