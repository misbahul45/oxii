# oxii

## Docker development

Install Docker Engine with the Compose plugin or Docker Desktop. From the repository root, run:

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

Open the web app at http://127.0.0.1:3000 and the API documentation at http://127.0.0.1:8000/docs. The first start installs the locked Bun and Python dependencies, creates missing local environment files, and applies migrations to the local Compose PostgreSQL database. Existing environment files are not overwritten. The stack uses the development-only `local_test` job dispatcher and mock LLM, with Langfuse disabled. PostgreSQL, Redis, and the application ports are published on loopback only.

To work in VS Code, install the Dev Containers extension and select **Dev Containers: Reopen in Container**. The container includes Bun, Python, uv, and the recommended language extensions. Source changes are mounted into the running services. Container dependency and build directories use Docker volumes.

The container user defaults to UID and GID 1000. On Linux, if your user has different IDs, export `OXII_UID` and `OXII_GID` before building to keep source files writable by your user.

Stop the stack with `docker compose -f compose.yaml -f compose.dev.yaml down`. This keeps the database and dependency volumes. The existing host-based commands below remain available.

Docker startup initializes checkpoint tables and creates a demo user without replacing an existing user's password. On a fresh setup, find the generated login in `.oxii-demo-credentials`. The file is private and excluded from Git.

To install dependencies:

```bash
bun install
```

To run:

```bash
bun run index.ts
```

This project was created using `bun init` in bun v1.4.0. [Bun](https://bun.com) is a fast all-in-one JavaScript runtime.

## Git hooks

Run `bun install --frozen-lockfile` at the repository root on the host to install Husky. The pre-commit hook checks staged changes across OXII for whitespace errors and conflict markers. Only the repository owner commits and pushes.

CI, the Docker development container, and production installs skip hook setup.

## Vercel

Deploy Web and API together from the repository root. See the [Vercel deployment runbook](docs/DEPLOYMENT.md) for project setup, environment variables, and cutover checks.

## Observed Limitations

### QStash local development (host binary not launched)

`scripts/qstash-dev.sh` (`bun run dev:qstash`) **does not launch the official QStash CLI binary on the host**.

Reason: verified stock `qstash-cli` 2.44.2 binds its HTTP listener to `0.0.0.0` (wildcard). A localhost TCP/HTTP probe can confirm reachability but does **not** prove loopback-only binding, and this repo does not prove host network-namespace containment for a directly launched binary.

Current safe behavior:
- If a QStash-compatible endpoint is already reachable on `127.0.0.1:${QSTASH_DEV_PORT:-8080}/v2/`, the script reports it and exits (it does not verify bind address ownership).
- If `JOB_DISPATCH_PROVIDER=local_test` (recommended for host-local dev), the script exits successfully with an explicit fallback message. No QStash server is needed; OXII uses the local_test transport (development/test only, rejected by production/preview settings validation).
- If `JOB_DISPATCH_PROVIDER=qstash` and no endpoint is reachable, the script fails with explicit fallback instructions. It does not download or start the stock host binary.

If you need a real QStash dev server, run it manually in an isolated container with loopback-only publication (e.g. `127.0.0.1:8080:8080`) and capture live evidence that the published port is loopback-only before using it. Do not launch the stock host binary directly.

### Workflow YAML syntax

The `.github/workflows/` files use plain double-quoted strings for Docker Compose `options` instead of the invalid `>--` folded scalar syntax. This ensures CI pipelines parse correctly.

## Test Commands

Run the quality and integration checks inside the development container:

```bash
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run check
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run test:integration
docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run smoke
docker compose -f compose.yaml -f compose.dev.yaml --profile testing run --rm e2e
```

The smoke and browser tests create local demo jobs. The browser test uses the local demo credentials.

| Command | Description |
|---|---|
| `bun run check` | Aggregate quality gates: lint, typecheck, unit tests, API contract sync, production build. Fails if required workspaces missing. |
| `bun run doctor` | Check tools, lockfiles, env files, ports, PostgreSQL, Redis and job-dispatch configuration. |
| `bun run dev:qstash` | QStash status/fallback check. Does **not** launch stock host binary; reports existing loopback endpoint or explicit `local_test` fallback. |
| `bun run infra:up` / `infra:down` | Docker Compose PostgreSQL + Redis lifecycle. |
| `bun run db:migrate` | Apply Alembic migrations. |
| `bun run smoke` | Exercise login, job submission, completion and events from the development container. |

## CI / GitHub Actions

The repository uses GitHub Actions workflows in `.github/workflows/` for continuous integration:

- `.github/workflows/check.yml` — runs lint, typecheck, unit tests, and API contract sync
- `.github/workflows/test.yml` — runs unit and integration tests with PostgreSQL/Redis services
- `.github/workflows/smoke.yml` — runs the local smoke test suite against Docker infrastructure

Each workflow is triggered on push to `main`/`develop` and on pull requests.
