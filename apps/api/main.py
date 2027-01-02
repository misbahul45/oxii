"""FastAPI application entry point for the OXII backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from oxii.api.administration_router import router as administration_router
from oxii.api.agents_router import router as agents_router
from oxii.api.approval_router import approval_router, approvals_router
from oxii.api.auth_router import router as auth_router
from oxii.api.auth_sessions_router import router as auth_sessions_router
from oxii.api.authentication_router import internal_router as internal_authentication_router
from oxii.api.authentication_router import router as authentication_router
from oxii.api.automation_policy_router import (
    automation_policies_router,
    automation_policy_router,
)
from oxii.api.billing_router import router as billing_router
from oxii.api.business_router import business_router
from oxii.api.chat_router import router as chat_router
from oxii.api.commerce_router import router as commerce_router
from oxii.api.decisions_router import router as decisions_router
from oxii.api.draft_router import router as draft_router
from oxii.api.finance_setup_router import router as finance_setup_router
from oxii.api.growth_router import router as growth_router
from oxii.api.import_sync_router import router as import_sync_router
from oxii.api.insights_router import router as insights_router
from oxii.api.integrations_router import router as integrations_router
from oxii.api.jobs_router import internal_router as internal_jobs_router
from oxii.api.jobs_router import router as jobs_router
from oxii.api.middleware import RequestContextMiddleware
from oxii.api.multimodal_router import router as multimodal_router
from oxii.api.notifications_router import notifications_router
from oxii.api.onboarding_router import router as onboarding_router
from oxii.api.payments_router import router as payments_router
from oxii.api.plans_router import router as plans_router
from oxii.api.platform_commands_router import router as platform_commands_router
from oxii.api.public_help_router import router as public_help_router
from oxii.api.settings_security_router import (
    settings_consent_router,
    settings_security_router,
)
from oxii.api.subscriptions_router import router as subscriptions_router
from oxii.api.support_router import router as support_router
from oxii.api.system_router import ready_check
from oxii.api.system_router import router as system_router
from oxii.api.team_router import router as team_router
from oxii.api.usage_router import router as usage_router
from oxii.api.workspaces_router import workspace_router as fg04_workspace_router
from oxii.api.workspaces_router import workspaces_router
from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.logging import configure_logging, get_logger
from oxii.modules.knowledge.ingest import MAX_INGEST_BYTES
from oxii.modules.multimodal.receipts import MAX_BYTES as MAX_RECEIPT_BYTES

logger = get_logger("oxii.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    """Application lifespan: initialize resources on startup."""
    settings = get_settings()

    logger.info(
        "oxii_startup",
        app_name=settings.app_name,
        app_env=settings.app_env.value,
    )

    # Configure structured logging
    configure_logging(settings)

    engine = create_engine(settings, pooled=True)
    app.state.session_factory = create_session_factory(engine)
    if settings.llm_provider.value == "openai":
        ai_factory = app.state.session_factory
        if (
            settings.app_env == AppEnv.DEVELOPMENT
            and settings.development_ai_workspace
            and settings.development_ai_plan_code
        ):
            from oxii.modules.copilot.development import DevelopmentMeter

            meter = DevelopmentMeter(
                ai_factory,
                settings.development_ai_workspace,
                settings.development_ai_plan_code,
            )
            app.state.agent_context_factory = meter.resolver
            app.state.ai_usage_provider = meter
        else:
            from oxii.modules.billing.service import UsageMeter
            from oxii.modules.copilot.subscription import SubscriptionMeter

            app.state.agent_context_factory = SubscriptionMeter(ai_factory).resolver
            app.state.ai_usage_provider = UsageMeter(ai_factory)
    from oxii.infrastructure.llm.factory import create_embedding_provider

    app.state.embedding_provider = create_embedding_provider(settings)
    logger.info("oxii_startup_complete")
    try:
        yield
    finally:
        try:
            runner = getattr(app.state, "job_runner", None)
            if runner is not None:
                await runner.shutdown()
            redis = getattr(app.state, "job_redis", None)
            if redis is not None:
                await redis.close()
        finally:
            await engine.dispose()
            del app.state.session_factory
            for key in ("job_service", "job_runner", "job_redis"):
                if hasattr(app.state, key):
                    delattr(app.state, key)
        logger.info("oxii_shutdown")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="OXII backend: FastAPI, LangGraph orchestration, PostgreSQL, Redis and QStash",
        lifespan=lifespan,
    )

    # Add request middleware
    app.add_middleware(
        RequestContextMiddleware,
        max_body_bytes=settings.max_request_body_bytes,
        body_limits={
            ("POST", "/api/v1/multimodal/requests"): MAX_RECEIPT_BYTES + 65536,
            ("POST", "/api/v1/knowledge/uploads"): MAX_INGEST_BYTES + 65536,
        },
    )

    # Register exception handlers
    from oxii.api.exception_handlers import register_exception_handlers

    register_exception_handlers(app)

    # Include API routers
    from oxii.api.workspace_router import local_router
    from oxii.api.workspace_router import router as workspace_router

    app.include_router(workspace_router, prefix="/api/v1")
    app.include_router(decisions_router, prefix="/api/v1")
    app.include_router(insights_router, prefix="/api/v1")
    app.include_router(billing_router, prefix="/api/v1")
    app.include_router(payments_router, prefix="/api/v1")
    app.include_router(platform_commands_router, prefix="/api/v1")
    app.include_router(multimodal_router, prefix="/api/v1")
    app.include_router(public_help_router, prefix="/api/v1")
    app.include_router(draft_router, prefix="/api/v1")
    app.include_router(commerce_router, prefix="/api/v1")
    app.include_router(finance_setup_router, prefix="/api/v1")
    app.include_router(growth_router, prefix="/api/v1")
    app.include_router(onboarding_router, prefix="/api/v1")
    if settings.app_env in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
        app.include_router(local_router, prefix="/api/v1")
    app.include_router(chat_router, prefix="/api/v1")
    app.include_router(business_router, prefix="/api/v1")
    app.include_router(plans_router, prefix="/api/v1")
    app.include_router(subscriptions_router, prefix="/api/v1")
    app.include_router(usage_router, prefix="/api/v1")
    app.include_router(jobs_router, prefix="/api/v1/jobs", tags=["jobs"])
    app.include_router(internal_jobs_router, prefix="/internal/jobs")
    app.include_router(internal_jobs_router, prefix="/api/internal/jobs", include_in_schema=False)
    app.include_router(agents_router, prefix="/api/v1/agents", tags=["agents"])
    app.include_router(system_router, prefix="/api/v1/system", tags=["system"])
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(auth_sessions_router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(
        authentication_router, prefix="/api/v1/authentication", tags=["authentication"]
    )
    app.include_router(
        internal_authentication_router, prefix="/internal/auth", include_in_schema=False
    )
    app.include_router(fg04_workspace_router, prefix="/api/v1/workspace", tags=["workspace"])
    app.include_router(workspaces_router, prefix="/api/v1/workspaces", tags=["workspaces"])
    app.include_router(team_router, prefix="/api/v1/team", tags=["team"])
    app.include_router(
        settings_security_router, prefix="/api/v1/settings-security", tags=["settings-security"]
    )
    app.include_router(
        settings_consent_router, prefix="/api/v1/settings/consent", tags=["settings-security"]
    )
    app.include_router(
        automation_policy_router, prefix="/api/v1/automation-policy", tags=["automation-policy"]
    )
    app.include_router(
        automation_policies_router, prefix="/api/v1/automation/policies", tags=["automation-policy"]
    )
    app.include_router(notifications_router, prefix="/api/v1/notifications", tags=["notifications"])
    app.include_router(approval_router, prefix="/api/v1/approval", tags=["approval"])
    app.include_router(approvals_router, prefix="/api/v1/approvals", tags=["approval"])
    app.include_router(support_router, prefix="/api/v1")
    app.include_router(administration_router, prefix="/api/v1")
    app.include_router(integrations_router, prefix="/api/v1", tags=["integrations"])
    app.include_router(import_sync_router, prefix="/api/v1", tags=["import-sync"])

    # Root health checks (no prefix)
    health = app.get("/health")(lambda: {"status": "ok"})
    app.get("/ready")(ready_check)
    app.get("/api", include_in_schema=False)(health)
    app.get("/api/health", include_in_schema=False)(health)
    app.get("/api/ready", include_in_schema=False)(ready_check)
    app.get("/api/openapi.json", include_in_schema=False)(app.openapi)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=settings.app_env is AppEnv.DEVELOPMENT,
    )
