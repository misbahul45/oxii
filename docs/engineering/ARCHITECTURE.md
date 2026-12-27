# Engineering Architecture

This document describes how code is organized inside each OXII workspace. For the
system-level view (services, data flow, QStash, LangGraph, Vercel), see
[`../ARCHITECTURE.md`](../ARCHITECTURE.md).

## Repository shape

```text
oxii/
├── apps/
│   ├── web/        Next.js App Router frontend + BFF route handlers (@oxii/web)
│   └── api/        FastAPI + LangGraph backend (@oxii/api task wrapper)
├── packages/
│   ├── contracts/  Canonical OpenAPI schema export/verification (@oxii/contracts)
│   └── api-client/ Orval-generated TypeScript client (@oxii/api-client)
├── docs/           System docs, ADRs and engineering standards
├── infrastructure/ Local service init scripts and QStash notes
└── scripts/        Developer scripts invoked by root package.json
```

## Frontend: feature-based architecture (`apps/web`)

```text
src/
├── app/             Next.js App Router: thin pages, layouts, route handlers (BFF)
├── components/
│   ├── ui/          shadcn/ui primitives — no business logic, no feature imports
│   └── shared/      cross-feature presentational components (no feature imports)
├── features/        feature modules owned end-to-end (components, hooks, api, schemas)
│   ├── auth/
│   ├── dashboard/
│   ├── jobs/
│   ├── copilot/
│   ├── orchestrator/
│   └── settings/
├── lib/             framework-agnostic config, API transport, auth/session utilities
├── hooks/           shared hooks
└── stores/          Zustand client-only UI state
```

Rules:

- A route file (`app/**/page.tsx`, `layout.tsx`, `route.ts`) composes features and
  handles Next.js concerns; it does not contain business logic or direct `fetch` calls.
- A feature owns its components, hooks, schemas, and API calls. Cross-feature imports go
  through explicit public exports (`features/<name>/index.ts`), never deep paths.
- `components/ui` must not import from `features/`, `app/`, or `lib/api`.
- Server-only modules (`lib/env.ts`, `lib/auth/session.ts`, `lib/api/backend.ts`) import
  `server-only` and are only called from Server Components, route handlers or server
  actions. Client Components never import them.
- Dependencies flow inward: `app` → `features` → (`components`, `lib`, `hooks`, `stores`).
  Shared modules never import upward from features or app routes.
- The browser talks to same-origin Next.js BFF routes (`/api/*`); the BFF is the only
  place that knows `API_URL` and `INTERNAL_API_SECRET`. Browser code imports generated
  request functions/types from `@oxii/api-client`, never internal QStash endpoints.

## Backend: modular monolith (`apps/api`)

```text
oxii/
├── api/v1/          HTTP routers and dependency wiring (thin transport layer)
├── core/            settings, database engine/session, security, errors, logging
├── infrastructure/  external adapters: llm, qstash, redis, observability
├── modules/         cohesive domain modules
│   ├── accounts/    tenants, users, membership
│   ├── auth/        login, session tokens, identity resolution
│   ├── jobs/        job state machine, repository, service, policies, schemas
│   ├── approvals/   human approval primitives (extension point)
│   ├── audit/       audit log model/repository
│   ├── agents/      agent registry and routing
│   ├── orchestration/ LangGraph graph, state, checkpointing, policies
│   ├── memory/      adaptive memory extension point
│   ├── knowledge/   knowledge/pgvector extension point
│   ├── digital_twin/ business digital twin extension point
│   └── system/      health, readiness, system status
├── scripts/         operational modules (export_openapi, migrate, seed, checkpoint)
└── tests/           unit, integration, security suites
```

Per-module layering:

```text
router (api/v1 or module router)
  ↓ validates request/response schemas only
service (business logic, transaction boundary, authorization decisions)
  ↓ uses
repository (SQLAlchemy tenant-scoped queries)
policies (pure domain rules: state transitions, limits, permissions)
schemas (Pydantic request/response DTOs)
models (SQLAlchemy ORM models)
```

Rules:

- Routers delegate business logic to services; they never query the database directly
  and never contain state-transition rules.
- Services own transactions and authorization checks; every tenant-owned query is
  scoped by `tenant_id`.
- Repositories encapsulate SQLAlchemy queries and never import FastAPI request/response
  objects.
- Domain policies are pure functions/types with no transport or database imports.
- Infrastructure adapters implement small interfaces (`base.py`) so tests can replace
  them (for example `local_test` job transport or the deterministic mock LLM provider).
- Background execution (`POST /internal/jobs/execute`) uses the exact same domain
  service as production QStash callbacks; it never bypasses policy or lease checks.

## Shared packages

- `packages/contracts` owns `openapi.json`, the canonical schema exported from FastAPI
  without a running server, plus export/verify scripts and contract tests.
- `packages/api-client` owns Orval configuration and generated TypeScript models/client
  under `src/generated`. Nothing in `src/generated` may be edited manually.
- `@oxii/web` depends on `@oxii/api-client` through `workspace:*`. The client targets the
  same-origin BFF or a server-only base URL; internal endpoints are never generated for
  browser use.
- `packages/ui` is created only if shared UI is genuinely needed; the starter keeps UI
  primitives inside `apps/web/src/components/ui`.

## Boundary enforcement

Tooling, not instructions alone, enforces critical rules:

| Rule | Enforcement |
| --- | --- |
| TypeScript strictness | `apps/web/tsconfig.json` strict mode + `tsc --noEmit` |
| Lint and import hygiene | ESLint (`eslint-config-next` + explicit rules) |
| Python lint/format | Ruff (`lint` and `format --check`) |
| Python typing | mypy strict mode with pydantic plugin |
| Server-only modules | `server-only` package import guards + ESLint restricted imports |
| Generated code untouched | `prettier` ignore + code review + contract verify in CI |
| Contract sync | `bun run check` / CI runs `generate:api --verify` |
| No secrets in browser bundles | Only `NEXT_PUBLIC_*` vars are exposed; internal secrets are read in `server-only` modules |
