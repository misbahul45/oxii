# OXII Engineering Instructions

## OXII Product Development Protocol

**CURRENT STAGE — SPECIFICATION AND DATABASE FOUNDATION.** Batasi pekerjaan pada dokumentasi, rencana, tata kelola, skema dan pengujian basis data. Penugasan fitur eksplisit berikutnya hanya membuka implementasi dalam lingkup tugas itu.

1. Baca [panduan](docs/README.md), [indeks](docs/INDEX.md) dan [status](docs/11-engineering-loop/CURRENT-STATE.md). Temukan tugas di [registri](docs/registry/implementation-tasks.json).
2. Periksa spesifikasi, rencana implementasi, dependensi, kriteria penerimaan tiap alur inti, BDD, kontrak data dan ADR terkait. Baca AGENTS.md setempat dan playbook PStack sebelum mengubah berkas.
3. Periksa Git dan Definition of Ready. Setiap cerita mandiri membutuhkan cabang khusus sesuai registri. Buat hanya saat aman dan diizinkan. Jangan mengubah pekerjaan lain.
4. Tulis uji untuk setiap aturan deterministik sebelum implementasi. Jaga modul per fitur, kode bersih, shadcn/ui, isolasi tenant, otorisasi alat AI dan persetujuan tindakan kritis. Setiap perubahan skema wajib memakai Alembic. Bahas perubahan kontrak publik sebelum penerapan.
5. Jalankan pemeriksaan Docker, sinkronkan dokumentasi dan rantai bukti, catat hasil serta risiko, lalu siapkan PR untuk ditinjau. PM dapat menggabungkan PR. Agen utama dapat melakukan merge atas instruksi pemilik repositori sesuai bagian Autonomy.

## Pemicu penugasan PM, D1, D2, dan D3

Gunakan [alokasi tugas](docs/10-project-management/MASTER-TASK-ALLOCATION.md) untuk PIC dan gelombang kerja. Baca [papan proyek](docs/10-project-management/PROJECT-BOARD.md) untuk bukti yang sudah ada dan [registri tugas](docs/registry/implementation-tasks.json) untuk ID serta nama branch.

| Pemicu dalam permintaan | Jalur kerja |
|---|---|
| `PM`, `Project Manager`, atau `AI Engineer` | Kerjakan tugas PIC PM atau koordinasi lintas tim. Tinjau bukti, kontrak, perubahan global, dan kesiapan penyedia. |
| `D1`, `Developer 1`, atau `orang 1` | Ambil tugas D1. Mulai triase dari bukti FG-02 di master. |
| `D2`, `Developer 2`, atau `orang 2` | Ambil tugas D2. Mulai triase dari landing dan bantuan publik FG-01. |
| `D3`, `Developer 3`, atau `orang 3` | Ambil tugas D3. Mulai triase dari pemilihan dan pergantian workspace FG-04. |
| `TASK-…` | Cari PIC dan branch tugas yang persis sama. Jika PIC yang diminta berbeda dari alokasi, laporkan selisihnya ke PM sebelum mengubah kode tugas. |

Gunakan pemicu saat pengguna menetapkan peran atau memberi instruksi kerja, misalnya `Lanjutkan pekerjaan orang 2` atau `D3 tinjau TASK-WSP-002`. Untuk permintaan pengerjaan tanpa ID tugas, pilih satu tugas PIC yang siap sesuai prioritas, bukti penyedia, dan Definition of Ready. Jika hasilnya tertahan, catat ID penyedia, PIC, dan bukti yang dibutuhkan. Untuk FG-02, FG-04, dan tugas AI yang sudah memiliki kode, tinjau baseline terlebih dahulu dan lengkapi selisih terhadap acceptance criteria.

Gunakan satu branch dan satu PR per tugas kecuali pemilik repositori secara eksplisit meminta merge langsung. PM mengoordinasikan perubahan router global, Alembic head, klien API hasil generator, navigasi global, Docker Compose, registri, dan keputusan acceptance. Pemicu PIC mengikuti tahap pengerjaan saat ini serta aturan Git dalam bagian Autonomy.

OXII (Orchestrated eXecution & Iterative Intelligence) is a polyglot monorepo. Write less code, of higher quality, proven to work.

| Part | Stack |
| --- | --- |
| `apps/web` | Next.js App Router |
| `apps/api` | FastAPI + LangGraph |
| `packages/*` | Shared contract packages |
| Tooling | Bun Workspaces + Turborepo (JS), `uv` (Python) |
| Data | PostgreSQL (Neon in prod), Redis (Upstash in prod), Upstash QStash for job callbacks |

## Non-negotiables

- Non-trivial task → read the installed PStack `poteto-mode/SKILL.md`, pick a playbook, copy its steps into the todo list. Read the file directly even if `/poteto-mode` was not typed.
- First message → restate the goal and the smallest change that meets it, then proceed.
- Before editing → read the existing code and the nearest nested `AGENTS.md`.
- Before using a skill → read its `SKILL.md`. Never invent a PStack skill. Never add PStack to application, Python, Docker or Vercel dependencies.
- Unfamiliar subsystem → `how`. Unclear design history → `why`.
- Code → name the data shape first. Crossing a function boundary → `architect`.
- A fork you can settle by running something → prototype it instead of asking.
- Small-looking change with wide reach → `blast-radius`.
- Contested design or risky diff → `interrogate`.
- TypeScript → `typescript-best-practices`.
- Bug or new deterministic behavior with a cheap test path → `tdd`.
- A number you measured → `benchmark-checklist`.
- Prose, replies included → `unslop`. Docs, PR descriptions, commit messages → `technical-writing`.
- Before review → `no-comments`.
- Long or unattended work → `show-me-your-work`.
- Before "done" → run the checks in **Verification**.

## Principles

Read the `principle-<kebab-title>` skill before applying it. Cite only the ones you read this session.

### Core
- **Laziness Protocol.** Make the smallest change that solves the problem. Do not restart or rebuild working parts.
- **Foundational Thinking.** Settle types, schemas, tables and shared state before logic.
- **Subtract Before You Add.** Remove dead code first. Delete it, never comment it out.
- **Minimize Reader Load.** Collapse one-caller wrappers. Shrink mutable scope.

### Architecture
- **Model the Domain.** Encode job states, agent graphs and repeated conditionals as state machines, typed models or registries.
- **Boundary Discipline.** Validate at HTTP, QStash, env and LLM boundaries. Trust internal types. Keep business logic pure.
- **Type System Discipline.** Make illegal states unrepresentable. Parse external data. Never lie to the compiler.
- **Make Operations Idempotent.** Jobs, seeds and migrations converge after retries and partial runs.
- **Separate Before Serializing Shared State.** Parallel workers never share a file, branch or key by accident.
- **Migrate Callers Then Delete Legacy APIs.** Migrate internal callers first. Keep public HTTP contracts backward-compatible during deployment transitions.

### Verification
- **Prove It Works.** Check the real artifact, not "it compiles".
- **Fix Root Causes.** Reproduce, trace to the first wrong state, fix there. No guards that only silence crashes.
- **Test Behavior, Not Implementation.** Assert what users of the code observe.
- **Sequence Work into Verifiable Units.** Each step ends in a passing check.
- **Explain the Number.** Know what limits a measurement before reporting it.

### Delegation and meta
- **Guard the Context Window.** Delegate bulk reading. Keep summaries.
- **Never Block on the Human.** Reversible work → proceed, then report. See **Autonomy**.
- **Encode Lessons in Structure.** Same correction twice → lint, type, test or script.

## Autonomy

- **Git authorization.** The primary agent may commit, merge and push on the repository owner's explicit instructions, including directly to `master` when requested. One instruction covers all named operations for that task without repeated confirmation. Subagents must leave Git history and remotes unchanged.
- **Git checks.** Verify the active GitHub account, Git author, remote and target branch. Review the staged diff and include only authorized changes. Run applicable checks before merging or pushing. Respect branch protections and required reviews. Never force-push, rewrite published history or bypass checks.
- **Just do it.** Read, edit, test, lint, generate contracts, run local infra, run local dev/test migrations and seeds.
- **Always ask first.** Vercel deployments, `db:reset`, any data deletion, anything using production credentials, messages to customers or third parties.
- **Session override.** "Run until done" → keep going. All restrictions in this section still apply.
- **Candor.** "No" is a valid answer. Push back when a change does not earn its place.

## Playbooks

Playbooks live in `poteto-mode/playbooks/`. Apply the OXII gate on top of the playbook steps.

| Task | Playbook | OXII gate |
| --- | --- | --- |
| Question about the code | `investigation` | Read-only. Cite file paths. |
| Defect | `bug-fix` | Reproduce, fix the root cause, add a focused regression test when a useful path exists. |
| New or changed behavior | `feature` | Follow **Cross-app order**. |
| Restructure | `refactoring` | Behavior unchanged, existing tests green. |
| Slowness | `perf-issue` | Measure a baseline before changing anything. |
| Design fork | `prototype` | Throwaway. Never merged. |
| Pull request | `opening-a-pr` | Keep commits focused and follow Git authorization under Autonomy. Use a Conventional Commits title. |
| Nothing fits | `figure-it-out` skill | Define checks before starting. |

## Cross-app order

For changes spanning both apps, verify each unit before the next.

1. Data shape and Pydantic schema.
2. Alembic migration.
3. Repository → service → router, with tenant scope.
4. `bun run generate:api`.
5. `apps/web` feature, then UI.

## Architecture

- Feature-based modules in both apps. Thin route files.
- API modules follow router → service → repository. Domain policies never depend on HTTP transport types.
- `apps/web/src/components/ui` holds no business logic and never imports features or routes.
- Client components never import server-only modules.
- Internal API secrets stay server-side, never `NEXT_PUBLIC_*`.
- Never hand-edit generated API client files.
- Repositories and services enforce tenant-scoped access.
- Agent tools cannot bypass executable-action policies.
- Create shared UI packages only when needed. Do not migrate a working single-frontend design system.

## UI

- Use existing or official shadcn/ui components before custom primitives in `apps/web/src/components/ui`.
- Compose feature components from the shared design system.
- Follow `apps/web/src/app/globals.css` and `apps/web/components.json`. No competing design tokens.

## Code

- Readable, simple, type-safe. TypeScript strict mode, Python strict mypy.
- No premature abstraction, unnecessary dependencies or duplicated business logic.
- Fail explicitly. Never fall back to insecure defaults.
- Small, cohesive files and functions.
- **No comments in code.** Never add inline comments, block comments, documentation comments, or commented out code to source files, scripts, or tests. Use descriptive names. Document intent and invariants in project docs.

## Tests

- Run all project tests and quality checks inside the Docker development container. Start it with `docker compose -f compose.yaml -f compose.dev.yaml up -d --build`, then use `docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api <command>`. Report any Docker or container blocker; do not silently fall back to host execution.
- New deterministic behavior requires meaningful automated verification. Prefer test-first.
- Run affected tests before declaring done. Never weaken or skip a test to pass.
- Infrastructure tests run through `test:integration` and `test:e2e`. Never skip them silently.
- Coverage and organization: `docs/engineering/TESTING.md`.

## Data, security, deployment

- PostgreSQL is the durable source of truth. Redis is only cache and coordination.
- Preserve job idempotency, execution ownership, leases, tenant isolation and audit records.
- Preserve authentication, authorization, input validation, secure configuration and safe logging.
- Treat external and AI-generated content as untrusted input.
- Never commit secrets. Keep them in server-only env files and Vercel environment variables.
- Never disable QStash signature verification or bypass authentication.
- Never reset or destroy a database automatically. `db:reset` is local only and needs explicit confirmation.
- Never run `db:migrate` or integration tests with production credentials.
- Deploy `apps/web` and `apps/api` to one Vercel project named `oxii` using the root `vercel.json`.
- No persistent production workers, always-running processes in Vercel Functions, filesystem-only durable state, unbounded SSE or infinite loops.
- Deployment steps and env vars: `docs/DEPLOYMENT.md`.

## Local job dispatch

- QStash handles production jobs. Local development uses the same signed receiver path.
- Safe default: `JOB_DISPATCH_PROVIDER=local_test`. Dev/test only; preview and production reject it. `bun run dev` skips QStash startup.
- `scripts/qstash-dev.sh` never launches the host QStash CLI. Stock `qstash-cli` 2.44.2 binds `0.0.0.0`. Localhost reachability does not prove loopback-only binding, and host-side containment is unproven.
- Endpoint already on `127.0.0.1:${QSTASH_DEV_PORT:-8080}/v2/` → scripts report it without claiming bind-address ownership.
- Provider `qstash` with no reachable endpoint → `dev` and `dev:qstash` fail with fallback instructions.
- A real QStash dev server runs only in an isolated container with loopback-only publication and live containment evidence (manual).
- See `scripts/qstash-dev.sh` and `scripts/dev.sh`.

## Verification

| Change | Run |
| --- | --- |
| Any code | `bun run check` |
| API contract | `bun run generate:api`, then `bun run generate:api -- --verify` |
| DB, Redis, jobs | `bun run infra:up`, then `bun run test:integration` |
| User flow | `bun run test:e2e` and drive the running app |
| Cross-stack, auth, async jobs | `bun run smoke` |
| CI parity | `bun run check:ci` |

Report each check as passed, failed, not run (why) or blocked (why). Never claim success without executed output.

CI in `.github/workflows/` runs on pushes to `main`/`develop` and on pull requests:

- `check.yml`: lint, typecheck, unit tests, API contract sync.
- `test.yml`: unit and integration tests with PostgreSQL/Redis.
- `smoke.yml`: smoke suite on Docker infrastructure.

## Subagents

- Use `poteto-agent` when available. Brief it with the goal, file pointers and constraints, including this file and the scoped `AGENTS.md`.
- Use a fresh agent for each fix or retry unless needed state lives in the old one.
- You own the result. Review the diff and write your own summary.
- Outside Cursor, map tool names through the **Harness** section of `poteto-mode`.

## Writing the reply

- Reply in the user's language. Keep code and identifiers in English.
- Lead with what changes for the user. Use short declarative sentences, no long dashes, no colon as a connector.
- Label each claim as measured, inferred or guess.
- Never hand the human a check you could run.
- Name each principle that changed a decision and what it changed.
- Final report covers goal, changes, verification, not run and risks.

## Scoped instructions

Read the relevant file before editing.

- `apps/web/AGENTS.md`: React, Next.js, shadcn/ui, frontend architecture and tests.
- `apps/api/AGENTS.md`: Python, FastAPI, SQLAlchemy, LangGraph, Redis/QStash and tests.
- `packages/api-client/AGENTS.md`: OpenAPI contract, Orval and generated client rules.
- `packages/ui/AGENTS.md`: only if that package exists.

Standards in `docs/engineering/`: `ARCHITECTURE.md`, `CODE-STANDARDS.md`, `TESTING.md`, `UI-STANDARDS.md`, `WORKFLOW.md`.

System docs: `docs/ARCHITECTURE.md`, `docs/DEPLOYMENT.md`, `docs/BACKGROUND-JOBS.md`, `docs/adr/`.

## Commands

Run from the root as `bun run <script>`.

| Group | Scripts |
| --- | --- |
| Setup | `setup` (deps, env files, infra, migrate, checkpoint, seed, contracts), `doctor` (tools, lockfiles, env, ports, services) |
| Run | `dev`, `dev:web`, `dev:api`, `dev:qstash` |
| Quality | `lint`, `format`, `format:check`, `typecheck`, `build`, `check`, `check:ci` |
| Test | `test`, `test:unit`, `test:coverage`, `test:integration` (needs infra), `test:e2e` (needs browser and stack), `smoke` |
| Infra | `infra:up`, `infra:down`, `infra:logs` |
| Database | `db:migrate`, `db:seed`, `db:checkpoint`, `db:reset` (ask, local only) |
| Contract | `generate:api` (`-- --verify` checks sync) |
| Deploy | `deploy`, `deploy --prod` (ask first) |

Never add a package script that references a nonexistent command. Keep this file compact and put detailed rules in scoped files.
