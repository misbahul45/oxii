# OXII Engineering Instructions

## Project

OXII — Orchestrated eXecution & Iterative Intelligence.

OXII is a polyglot monorepo: a Next.js App Router frontend (`apps/web`), a FastAPI +
LangGraph backend (`apps/api`), and shared contract packages (`packages/*`). Bun
Workspaces and Turborepo orchestrate JavaScript tasks; `uv` manages Python. PostgreSQL
(Neon in production) is the durable source of truth, Redis (Upstash in production)
supports cache and coordination, and Upstash QStash delivers background job callbacks.

## Default workflow

- Use the installed PStack `poteto-mode` workflow as the default entry point for
  non-trivial engineering tasks, then load the specific installed PStack skill that fits
  the problem (architecture, TypeScript, TDD, debugging, review, verification).
- Read the installed skill instructions before invoking them. Do not invent PStack
  skills or add PStack to application, Python, Docker or Vercel dependencies.
- Inspect existing code and relevant nested `AGENTS.md` files before changing anything.
- Make the smallest change that satisfies the requirement. Do not restart or rebuild
  working parts of the project unnecessarily.

## UI

- Always prefer existing and official shadcn/ui components before implementing custom UI
  primitives in `apps/web/src/components/ui`.
- Compose feature-specific components from the shared design system; keep business logic
  out of UI primitives and route files.
- Follow the visual system in `apps/web/src/app/globals.css` and the shadcn configuration
  in `apps/web/components.json`. Do not introduce competing design tokens.

## Architecture

- Use feature-based modular architecture in both apps.
- Keep route files thin; keep UI primitives free of business logic.
- Keep FastAPI domain modules cohesive (router → service → repository) and domain
  policies free of HTTP transport types.
- Preserve explicit dependency boundaries:
  - `apps/web/src/components/ui` never imports features or routes.
  - Client components never import server-only modules.
  - Internal API secrets stay server-side (never `NEXT_PUBLIC_*`).
  - Generated API client files are never edited by hand.
  - Repositories and services enforce tenant-scoped access.
  - Agent tools cannot bypass executable-action policies.
- Shared UI packages exist only if they are actually needed; do not migrate a working
  single-frontend design system unnecessarily.

## Code quality

- Prefer readable, simple, type-safe code. TypeScript strict mode and Python strict mypy.
- Avoid premature abstraction, unnecessary dependencies and duplicated business logic.
- Fail explicitly instead of silently falling back to insecure defaults.
- Keep files and functions focused; prefer small cohesive modules.
- Never add comments to code, including source files, scripts and tests. Use descriptive
  names and explain intent and invariants in project documentation.

## Tests

- New deterministic behavior requires meaningful automated verification.
- Prefer test-first development where practical: write a failing test, make it pass,
  then refactor.
- Bug fixes receive a focused regression test when a useful test path exists.
- Run affected tests before declaring completion. Do not weaken or skip tests to pass.
- Infrastructure-dependent tests remain available through explicit commands
  (`test:integration`, `test:e2e`); they are not silently skipped.
- Coverage expectations and test organization are documented in
  `docs/engineering/TESTING.md`.

## Data integrity

- PostgreSQL is the durable source of truth. Redis supports cache and coordination only.
- QStash handles production background job delivery; local development uses the same
  signed receiver path (the `local_test` transport is development/test only).
- Preserve job idempotency, execution ownership, leases, tenant isolation and audit
  records. Never reset or destroy databases automatically; `db:reset` requires explicit
  confirmation and is local-development only.
- `db:migrate` and integration tests must not run against production credentials.

## Deployment

- Preserve compatibility with Vercel: `apps/web` deploys as `oxii-web` (Next.js) and
  `apps/api` deploys as `oxii-api` (FastAPI on the Python runtime).
- Do not introduce persistent production background workers, always-running local
  processes in Vercel Functions, filesystem-only durable state, unbounded SSE or
  infinite execution loops.
- Deployment steps and environment variables are documented in `docs/DEPLOYMENT.md`.

## Security

- Preserve authentication, tenant isolation, authorization, input validation, secure
  configuration, safe logging and idempotency.
- Never commit real secrets, tokens or credentials. Secrets stay in server-only
  environment files and Vercel environment variables.
- Treat external and AI-generated content as untrusted input.
- Never disable QStash signature verification or bypass authentication as a shortcut.

## Verification

- Do not claim success without executed verification. Report actual test outcomes and
  known limitations.
- Use `bun run check` for the fast aggregate quality gates, `bun run test:integration`
  with local infrastructure, and `bun run smoke` for the end-to-end local check.
- Mark unexecuted or blocked checks clearly instead of reporting them as passed.

## Scoped instructions

Read the relevant nested file before editing:

- `apps/web/AGENTS.md` — React, Next.js, shadcn/ui, frontend architecture and tests.
- `apps/api/AGENTS.md` — Python, FastAPI, SQLAlchemy, LangGraph, Redis/QStash and tests.
- `packages/api-client/AGENTS.md` — OpenAPI contract, Orval and generated client rules.
- `packages/ui/AGENTS.md` — only if the shared UI package exists.

Detailed standards live in `docs/engineering/`:

- `docs/engineering/ARCHITECTURE.md`
- `docs/engineering/CODE-STANDARDS.md`
- `docs/engineering/TESTING.md`
- `docs/engineering/UI-STANDARDS.md`
- `docs/engineering/WORKFLOW.md`

System-level documentation: `docs/ARCHITECTURE.md`, `docs/DEPLOYMENT.md`,
`docs/BACKGROUND-JOBS.md` and `docs/adr/`.

## Commands

Root commands (all implemented in `package.json`):

| Command | Purpose |
| --- | --- |
| `bun run setup` | Install dependencies, create local env files, start infra, migrate, checkpoint, seed, generate API contracts |
| `bun run doctor` | Check tools, lockfiles, env files, ports, PostgreSQL, Redis and QStash configuration |
| `bun run dev` | Start FastAPI and Next.js with the configured job dispatch transport |
| `bun run dev:web` | Start only Next.js through Turborepo |
| `bun run dev:api` | Start only FastAPI |
| `bun run dev:qstash` | Check a local QStash endpoint or the configured development fallback |
| `bun run build` | Build workspace packages and the Next.js production bundle |
| `bun run lint` | Run ESLint and Ruff across workspaces |
| `bun run format` | Format workspaces |
| `bun run format:check` | Verify formatting without writing |
| `bun run typecheck` | TypeScript and mypy type checking |
| `bun run test` | Workspace test tasks |
| `bun run test:unit` | Frontend and backend unit tests |
| `bun run test:integration` | PostgreSQL/Redis integration tests (requires infra) |
| `bun run test:e2e` | Playwright end-to-end tests (requires browser + running stack) |
| `bun run test:coverage` | Unit tests with coverage reports and thresholds |
| `bun run check` | Aggregate lint, typecheck, unit tests, contract sync check and production build |
| `bun run infra:up` / `infra:down` / `infra:logs` | Docker Compose PostgreSQL + Redis lifecycle |
| `bun run db:migrate` | Apply Alembic migrations |
| `bun run db:seed` | Deterministic development seed |
| `bun run db:checkpoint` | Initialize LangGraph checkpoint storage |
| `bun run db:reset` | Confirmed local-only database/Redis reset |
| `bun run generate:api` | Export OpenAPI schema and regenerate the Orval client (`-- --verify` checks sync) |
| `bun run smoke` | End-to-end local smoke test (web, API, infra, authenticated async job) |
| `bun run deploy:web` / `deploy:api` | Vercel production deployment after explicit confirmation |
| `bun run check:ci` | Run the same quality gates as the GitHub Actions CI workflow |

Never add package scripts that reference nonexistent commands. Keep this file compact and
put detailed rules in the scoped files linked above.

## CI / GitHub Actions

The repository uses GitHub Actions workflows in `.github/workflows/` for continuous integration:

- `.github/workflows/check.yml` — runs lint, typecheck, unit tests, and API contract sync
- `.github/workflows/test.yml` — runs unit and integration tests with PostgreSQL/Redis services
- `.github/workflows/smoke.yml` — runs the local smoke test suite against Docker infrastructure

Each workflow is triggered on push to `main`/`develop` and on pull requests.

## QStash / local job dispatch

`scripts/qstash-dev.sh` (`bun run dev:qstash`) **does not launch the official QStash CLI binary on the host**.
Verified stock `qstash-cli` 2.44.2 binds `0.0.0.0` (wildcard); localhost TCP/HTTP reachability does not prove loopback-only binding, and host-side namespace containment is not proven.

- Safe host-local default: `JOB_DISPATCH_PROVIDER=local_test` (dev/test only; production/preview reject it). `bun run dev` skips QStash startup in this mode.
- If a QStash-compatible endpoint is already reachable on `127.0.0.1:${QSTASH_DEV_PORT:-8080}/v2/`, scripts report it but do not claim bind-address ownership.
- If `JOB_DISPATCH_PROVIDER=qstash` and no endpoint is reachable, `dev:qstash`/`dev` fail with explicit fallback instructions; no stock host binary is started.
- A real QStash dev server may only be used when run in an isolated container with loopback-only publication and live containment evidence (manual, not automated by these scripts).

See `scripts/qstash-dev.sh` and `scripts/dev.sh`.
