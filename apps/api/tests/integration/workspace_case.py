from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi.encoders import jsonable_encoder
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspace.operations import Command, perform
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership


class Shop:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.tenant = Tenant(name="Shop", slug=str(uuid4()))
        db.add(self.tenant)
        self.actors: dict[str, Identity] = {}

    async def actor(self, role: str) -> Identity:
        if role not in self.actors:
            await self.db.flush()
            now = datetime.now(UTC)
            if role == "ADMIN":
                home = (
                    await self.db.scalars(
                        select(Tenant).where(Tenant.slug == "oxii-platform-internal")
                    )
                ).first()
                if home is None:
                    home = Tenant(name="OXII Platform", slug="oxii-platform-internal")
                    self.db.add(home)
                    await self.db.flush()
            else:
                home = self.tenant
            user = User(
                tenant_id=home.id,
                email=f"{uuid4()}@example.test",
                role=role,
                password_hash="unused",
                email_verified_at=now,
            )
            self.db.add(user)
            await self.db.flush()
            login = AuthSession(
                user_id=user.id, tenant_id=home.id, expires_at=now + timedelta(hours=1)
            )
            self.db.add(login)
            await self.db.flush()
            self.actors[role] = Identity(
                user.id, user.tenant_id, user.email, role, "session", login.id
            )
        return self.actors[role]

    async def provision_user(self) -> Identity:
        user = await self.actor("USER")
        self.db.add(
            WorkspaceMembership(tenant_id=user.tenant_id, user_id=user.user_id, role="USER")
        )
        await BusinessOwnershipRepository().create_ownership(
            self.db, tenant_id=user.tenant_id, owner_user_id=user.user_id
        )
        await self.db.flush()
        return user

    async def run(
        self, role: str, cls: type[Command], *, key: str | None = None, **fields: Any
    ) -> dict[str, Any]:
        actor = await self.actor(role)
        command = cls.model_validate({"workspace_slug": self.tenant.slug, **fields})
        async with self.db.begin_nested():
            return await perform(self.db, actor, command, key or str(uuid4()))


ROUTES = {
    "Reauthenticate": "decisions/reauth",
    "ApproveDecision": "decisions/requests",
    "ReadNotice": "notifications/requests",
    "SetNoticePreferences": "notifications/preferences",
    "Publish": "knowledge/requests",
    "Archive": "knowledge/documents/{document_id}/archive",
    "AskReturns": "copilot/requests",
    "Answer": "copilot/answers",
    "ComputeMetric": "analytics/requests",
    "ReviewSignal": "proactive-intelligence/requests",
    "Acknowledge": "alerts/{alert_id}/acknowledge",
    "SetPolicy": "automation-policy/requests",
    "Propose": "action-center/requests",
    "Cancel": "actions/{action_id}/cancel",
    "Approve": "approval/requests",
    "Execute": "execution/requests",
    "Retry": "executions/{execution_id}/retry",
    "Evaluate": "outcome/requests",
    "DraftHypothesis": "learning/requests",
    "ReviewHypothesis": "learning/hypotheses/{hypothesis_id}/review",
    "Link": "knowledge-graph/requests",
    "Resolve": "knowledge-graph/entities/resolve",
    "Confirm": "memory/requests",
    "Revoke": "memory/{memory_id}/revoke",
    "SavePreferences": "personalization/requests",
    "ResetPreferences": "personalization/reset",
    "ConfigureWorkspace": "workspace/settings",
}


class HttpShop(Shop):
    async def run(
        self, role: str, cls: type[Command], *, key: str | None = None, **fields: Any
    ) -> dict[str, Any]:
        actor = await self.actor(role)
        await self.db.flush()
        token = create_session_token(
            user_id=actor.user_id,
            tenant_id=actor.tenant_id,
            email=actor.email,
            role=actor.role,
            session_id=actor.session_id,
            secret=get_settings().session_secret_value,
            ttl_seconds=300,
        )
        factory = async_sessionmaker(
            await self.db.connection(),
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        app = create_app()
        app.dependency_overrides[get_session_factory] = lambda: factory
        template = ROUTES[cls.__name__]
        path = template.format(**fields)
        body = {k: v for k, v in fields.items() if "{" + k + "}" not in template}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/{path}",
                json=jsonable_encoder({"workspace_slug": self.tenant.slug, **body}),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Idempotency-Key": key or str(uuid4()),
                },
            )
        if response.status_code == 403:
            raise ForbiddenError()
        if response.status_code == 409:
            raise ValueError(response.json()["error"]["message"])
        assert response.status_code == 200, response.text
        return response.json()["data"]


@pytest.fixture(params=[Shop, HttpShop], ids=["service", "http"])
def shop_factory(request):
    return request.param
