# OXII Backend API — AGENTS.md

## Technology Stack

- **FastAPI** (Python 3.12) — API framework
- **LangGraph** — AI agent orchestration
- **PostgreSQL** (asyncpg) — Durable source of truth
- **pgvector** — Vector similarity search
- **Upstash Redis** — Cache and coordination
- **Upstash QStash** — Background job delivery
- **Pydantic v2** — Data validation and settings
- **Alembic** — Database migrations

## Architecture

Feature-based modular monolith under `oxii/modules/`:

- `modules/jobs/` — Job submission, execution, state machine
- `modules/agents/` — Agent registry and routing
- `modules/auth/` — Authentication and authorization
- `modules/orchestration/` — LangGraph workflow state
- `modules/core/` — Configuration, database, security, logging
- `modules/infrastructure/` — Redis, QStash, LLM providers

## API Structure

### Versioned REST API

All endpoints versioned under `/api/v1/`:

- **Jobs**: `POST /api/v1/jobs`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `GET /api/v1/jobs/{id}/events`, `GET /api/v1/jobs/summary`
- **Agents**: `GET /api/v1/agents`, `POST /api/v1/agents/run`
- **Auth**: `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`
- **System**: `GET /api/v1/system/status`, `GET /api/v1/health`, `GET /api/v1/ready`
- **BFF (same-origin)**: `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`, `GET /api/jobs/{id}/events`

### Internal Endpoints (BFF → FastAPI only)

- `POST /internal/jobs/execute` — QStash callback-verified job execution
- `POST /internal/jobs/recover-dispatch` — Lease recovery and dispatch recovery

### Health Checks

- `GET /health` — Application liveness
- `GET /ready` — Infrastructure readiness (PostgreSQL, Redis)
- `GET /api/health` — BFF health
- `GET /api/ready` — BFF readiness

## API Contract

- All responses use canonical error envelope: `{"error": {"code": "...", "message": "..."}, "request_id": "uuid"}`
- Success responses: `{"data": {...}, "request_id": "uuid"}`
- Request IDs propagated via `x-request-id` header
- Tenant-scoped authorization on all resource endpoints
- Idempotency keys prevent duplicate job submissions

## Key Models

- `Job` — Job execution record with state machine (queued → running → completed/failed)
- `AgentRun` — LangGraph execution thread with checkpointing
- `DispatchOutbox` — QStash dispatch records for recovery
- `JobEvent` — Immutable execution event log
- `Tenant` / `User` — Tenant isolation and authentication

## Dependencies

Runtime (from `pyproject.toml`):

```
fastapi, uvicorn, pydantic, pydantic-settings, python-multipart, httpx,
tenacity, structlog, langgraph, langchain-core, langchain-openai,
langgraph-checkpoint-postgres, langchain-mcp-adapters, langfuse,
sqlalchemy, alembic, asyncpg, psycopg[binary,pool], pgvector,
redis, upstash-redis, qstash, pyjwt, pwdlib[argon2], cryptography
```

Dev (from `pyproject.toml`):

```
pytest, pytest-asyncio, pytest-cov, ruff, mypy
```

## Development Commands

| Command | Description |
|---|---|
| `bun run dev:api` | Start FastAPI server via Bun |
| `bun run migrate` | Apply Alembic migrations |
| `bun run db:seed` | Seed deterministic development data |
| `bun run generate:api` | Regenerate Orval API client |
| `bun run check` | Run quality gates (lint + typecheck + tests) |
| `bun run test:unit` | Run unit tests |
| `bun run test:integration` | Run integration tests (requires PostgreSQL/Redis) |

## Adding New Routes

1. Create endpoint function in appropriate router file (`oxii/api/*_router.py`)
2. Register router in `main.py` via `app.include_router()`
3. Add Pydantic schemas in `oxii/modules/*/schemas.py`
4. Add repository functions in `oxii/modules/*/repository.py`
5. Add service logic in `oxii/modules/*/service.py`
6. Write unit and integration tests in `tests/`

## Security

- All auth endpoints require valid credentials
- Tenant isolation: users can only access their own resources
- Password hashing via `pwdlib` with Argon2
- JWT tokens for session management
- QStash signature verification on internal callbacks
- Rate limiting per tenant/user
- CORS configured per environment

## Debugging

- Request IDs tracked via `x-request-id` header
- Structured logging with secret redaction
- Redis cache for job state (authoritative source: PostgreSQL)
- LangGraph checkpoint persistence via PostgreSQL
- QStash message signatures verified on callback