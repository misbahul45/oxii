from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.security import create_session_token
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_http_requires_live_session_bound_to_workspace_and_rechecks_replays() -> None:
    app = create_app()
    settings = get_settings()
    engine = create_engine(settings)
    try:
        async with engine.connect() as connection, connection.begin() as transaction:
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            app.dependency_overrides[get_session_factory] = lambda: factory
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                actor = await shop.actor("owner")
                slug = shop.tenant.slug
                await db.commit()
            token = create_session_token(
                user_id=actor.user_id,
                tenant_id=actor.tenant_id,
                email=actor.email,
                role=actor.role,
                session_id=actor.session_id,
                secret=settings.session_secret_value,
                ttl_seconds=300,
            )
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                url = "/api/v1/knowledge/requests"
                body = {
                    "workspace_slug": slug,
                    "subject": "retur",
                    "content": "Nomor pesanan",
                    "document_id": str(uuid4()),
                    "version": 1,
                }
                assert (await client.post(url, json=body)).status_code == 401
                client.headers["Authorization"] = f"Bearer {token}"
                assert (await client.post(url, json=body)).status_code == 422
                client.headers["Idempotency-Key"] = str(uuid4())
                assert (await client.post(url, json={**body, "tenant_id": slug})).status_code == 422
                assert (
                    await client.post(url, json={**body, "workspace_slug": "other"})
                ).status_code == 403
                first = await client.post(url, json=body)
                second = await client.post(url, json=body)
                assert first.status_code == second.status_code == 200
                assert first.json()["data"] == second.json()["data"]
                assert first.json()["request_id"] != second.json()["request_id"]
                conflict = await client.post(url, json={**body, "content": "Different"})
                assert conflict.status_code == 409
                client.headers["Idempotency-Key"] = str(uuid4())
                answer = await client.post(
                    "/api/v1/copilot/requests",
                    json={"workspace_slug": slug, "question": "Syarat retur?"},
                )
                data = answer.json()["data"]
                assert data["answer"] == "Nomor pesanan"
                version = data["sources"][0]
                source = await client.get(
                    f"/api/v1/knowledge/versions/{version}", params={"workspace_slug": slug}
                )
                assert source.json()["data"]["content"] == data["citations"][0]["quote"]
            await transaction.rollback()
    finally:
        await engine.dispose()
