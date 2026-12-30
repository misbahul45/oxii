from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, insert, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.security import Identity, create_session_token
from oxii.modules.workspace.models import WorkspaceRecord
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
                editor = await shop.actor("editor")
                member = await shop.actor("member")
                slug = shop.tenant.slug
                await db.commit()
            tokens = {
                identity.role: create_session_token(
                    user_id=identity.user_id,
                    tenant_id=identity.tenant_id,
                    email=identity.email,
                    role=identity.role,
                    session_id=identity.session_id,
                    secret=settings.session_secret_value,
                    ttl_seconds=300,
                )
                for identity in (actor, editor, member)
            }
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
                client.headers["Authorization"] = f"Bearer {tokens['owner']}"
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
                library = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "pesanan"},
                )
                assert library.status_code == 200
                items = library.json()["data"]["items"]
                assert len(items) == 1
                assert items[0]["version_id"] == first.json()["data"]["version_id"]
                assert items[0]["subject"] == "retur"
                missing = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "tidak-ada"},
                )
                assert missing.status_code == 200
                assert missing.json()["data"]["items"] == []
                wrong_workspace = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": "other"},
                )
                assert wrong_workspace.status_code == 403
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
                client.headers["Idempotency-Key"] = str(uuid4())
                newer = await client.post(
                    url, json={**body, "version": 2, "content": "Retur tujuh hari"}
                )
                assert newer.status_code == 200
                stale_search = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "pesanan"},
                )
                assert stale_search.status_code == 200
                assert stale_search.json()["data"]["items"] == []
                latest_search = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "tujuh"},
                )
                assert latest_search.status_code == 200
                assert (
                    latest_search.json()["data"]["items"][0]["version_id"]
                    == newer.json()["data"]["version_id"]
                )
                history = await client.get(
                    f"/api/v1/knowledge/documents/{body['document_id']}/versions",
                    params={"workspace_slug": slug},
                )
                assert history.status_code == 200
                versions = history.json()["data"]["items"]
                assert [item["version"] for item in versions] == [2, 1]
                assert [item["active"] for item in versions] == [True, False]
                assert all("content" not in item for item in versions)
                older_page = await client.get(
                    f"/api/v1/knowledge/documents/{body['document_id']}/versions",
                    params={"workspace_slug": slug, "limit": 1, "offset": 1},
                )
                assert older_page.status_code == 200
                assert [item["version"] for item in older_page.json()["data"]["items"]] == [1]
                upload_data = {
                    "workspace_slug": slug,
                    "document_id": str(uuid4()),
                    "subject": "panduan retur",
                    "version": "1",
                }
                upload_file = {"file": ("retur.txt", b"Syarat retur dengan nota", "text/plain")}
                client.headers["Idempotency-Key"] = str(uuid4())
                uploaded = await client.post(
                    "/api/v1/knowledge/uploads", data=upload_data, files=upload_file
                )
                replayed = await client.post(
                    "/api/v1/knowledge/uploads", data=upload_data, files=upload_file
                )
                assert uploaded.status_code == replayed.status_code == 200
                assert uploaded.json()["data"] == replayed.json()["data"]
                uploaded_version = uploaded.json()["data"]["version_id"]
                uploaded_source = await client.get(
                    f"/api/v1/knowledge/versions/{uploaded_version}",
                    params={"workspace_slug": slug},
                )
                assert uploaded_source.status_code == 200
                assert uploaded_source.json()["data"]["content"] == "Syarat retur dengan nota"
                client.headers["Idempotency-Key"] = str(uuid4())
                uploaded_answer = await client.post(
                    "/api/v1/copilot/answers",
                    json={
                        "workspace_slug": slug,
                        "subject": "panduan retur",
                        "question": "Apa isi panduan retur?",
                    },
                )
                assert uploaded_answer.status_code == 200
                assert uploaded_answer.json()["data"]["sources"] == [uploaded_version]
                assert uploaded_answer.json()["data"]["citations"][0]["quote"] == (
                    "Syarat retur dengan nota"
                )
                client.headers["Idempotency-Key"] = str(uuid4())
                rejected = await client.post(
                    "/api/v1/knowledge/uploads",
                    data={**upload_data, "document_id": str(uuid4()), "subject": "fake-pdf"},
                    files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
                )
                assert rejected.status_code in {409, 422}
                rejected_search = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "fake-pdf"},
                )
                assert rejected_search.status_code == 200
                assert rejected_search.json()["data"]["items"] == []
                client.headers["Idempotency-Key"] = str(uuid4())
                empty_upload = await client.post(
                    "/api/v1/knowledge/uploads",
                    data={**upload_data, "document_id": str(uuid4()), "subject": "blank-source"},
                    files={"file": ("empty.txt", b"   \n", "text/plain")},
                )
                assert empty_upload.status_code == 422
                empty_search = await client.get(
                    "/api/v1/knowledge/documents",
                    params={"workspace_slug": slug, "q": "blank-source"},
                )
                assert empty_search.status_code == 200
                assert empty_search.json()["data"]["items"] == []
                client.headers["Idempotency-Key"] = str(uuid4())
                large = await client.post(
                    "/api/v1/knowledge/uploads",
                    data={**upload_data, "document_id": str(uuid4())},
                    files={"file": ("long.txt", b"Retur dengan nota. " * 4000, "text/plain")},
                )
                assert large.status_code == 200
                assert large.json()["data"]["chunk_count"] > 1
                chunks = (
                    await connection.scalars(
                        select(WorkspaceRecord.payload).where(
                            WorkspaceRecord.tenant_id == actor.tenant_id,
                            WorkspaceRecord.kind == "knowledge_chunk",
                            WorkspaceRecord.payload["version_id"].astext
                            == large.json()["data"]["version_id"],
                        )
                    )
                ).all()
                assert sorted(chunk["index"] for chunk in chunks) == list(range(len(chunks)))
                assert len(chunks) == large.json()["data"]["chunk_count"]
                client.headers["Idempotency-Key"] = str(uuid4())
                oversized_json = await client.post(
                    url,
                    json={**body, "document_id": str(uuid4()), "content": "x" * 70000},
                )
                assert oversized_json.status_code == 413
                client.headers["Authorization"] = f"Bearer {tokens['editor']}"
                editor_library = await client.get(
                    "/api/v1/knowledge/documents", params={"workspace_slug": slug}
                )
                assert editor_library.status_code == 200
                client.headers["Idempotency-Key"] = str(uuid4())
                editor_upload = await client.post(
                    "/api/v1/knowledge/uploads",
                    data={**upload_data, "document_id": str(uuid4())},
                    files={"file": ("editor.txt", b"Panduan editor", "text/plain")},
                )
                assert editor_upload.status_code == 200
                client.headers["Authorization"] = f"Bearer {tokens['member']}"
                denied_library = await client.get(
                    "/api/v1/knowledge/documents", params={"workspace_slug": slug}
                )
                assert denied_library.status_code == 403
                denied_history = await client.get(
                    f"/api/v1/knowledge/documents/{body['document_id']}/versions",
                    params={"workspace_slug": slug},
                )
                assert denied_history.status_code == 403
                client.headers["Idempotency-Key"] = str(uuid4())
                denied_upload = await client.post(
                    "/api/v1/knowledge/uploads",
                    data={**upload_data, "document_id": str(uuid4())},
                    files={"file": ("member.txt", b"Panduan member", "text/plain")},
                )
                assert denied_upload.status_code == 403
            await transaction.rollback()
    finally:
        await engine.dispose()


async def _publish_via_http(
    client: AsyncClient, slug: str, subject: str, content: str
) -> None:
    response = await client.post(
        "/api/v1/knowledge/requests",
        json={
            "workspace_slug": slug,
            "subject": subject,
            "content": content,
            "document_id": str(uuid4()),
            "version": 1,
        },
    )
    assert response.status_code == 200, response.text


LibrarySetup = tuple[FastAPI, AsyncEngine, AsyncConnection, str, str, Identity]


@pytest.fixture
async def library_http() -> AsyncIterator[LibrarySetup]:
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
            yield app, engine, connection, slug, token, actor
            await transaction.rollback()
    finally:
        await engine.dispose()


async def test_http_subject_search_treats_percent_and_underscore_literally(
    library_http: LibrarySetup,
) -> None:
    app, _, _, slug, token, _ = library_http
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        client.headers["Authorization"] = f"Bearer {token}"
        documents = {
            "a_b": "kata unik satu",
            "axb": "kata unik dua",
            "100%": "kata unik tiga",
            "100x": "kata unik empat",
        }
        for subject, content in documents.items():
            client.headers["Idempotency-Key"] = str(uuid4())
            await _publish_via_http(client, slug, subject, content)
        expectations = {"a_b": {"a_b"}, "100%": {"100%"}, "%": {"100%"}}
        for query, expected in expectations.items():
            listed = await client.get(
                "/api/v1/knowledge/documents",
                params={"workspace_slug": slug, "q": query},
            )
            assert listed.status_code == 200
            subjects = {item["subject"] for item in listed.json()["data"]["items"]}
            assert subjects == expected, f"query {query!r} matched {subjects}"


async def test_http_library_listing_query_count_and_integrity_checks(
    library_http: LibrarySetup,
) -> None:
    app, engine, connection, slug, token, actor = library_http
    statements = {"count": 0}

    def count_statement(*args: object) -> None:
        statements["count"] += 1

    event.listen(engine.sync_engine, "before_cursor_execute", count_statement)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            client.headers["Authorization"] = f"Bearer {token}"
            for subject in ("alpha", "beta"):
                client.headers["Idempotency-Key"] = str(uuid4())
                await _publish_via_http(client, slug, subject, f"isi {subject} unik")
            statements["count"] = 0
            first = await client.get(
                "/api/v1/knowledge/documents", params={"workspace_slug": slug}
            )
            assert first.status_code == 200
            assert len(first.json()["data"]["items"]) == 2
            baseline = statements["count"]
            for subject in ("gamma", "delta", "epsilon", "zeta"):
                client.headers["Idempotency-Key"] = str(uuid4())
                await _publish_via_http(client, slug, subject, f"isi {subject} unik")
            statements["count"] = 0
            second = await client.get(
                "/api/v1/knowledge/documents", params={"workspace_slug": slug}
            )
            assert second.status_code == 200
            assert len(second.json()["data"]["items"]) == 6
            assert statements["count"] == baseline, "listing query count grew with documents"
            document = (
                await connection.execute(
                    select(WorkspaceRecord.id, WorkspaceRecord.payload).where(
                        WorkspaceRecord.tenant_id == actor.tenant_id,
                        WorkspaceRecord.kind == "document",
                        WorkspaceRecord.payload["subject"].astext == "alpha",
                    )
                )
            ).one()
            revision_id = document.payload["version_id"]
            forged = {
                "tenant_id": actor.tenant_id,
                "kind": "document",
                "id": uuid4(),
                "payload": {**document.payload, "latest_id": revision_id},
            }
            await connection.execute(insert(WorkspaceRecord).values(**forged))
            forged_listing = await client.get(
                "/api/v1/knowledge/documents", params={"workspace_slug": slug}
            )
            assert forged_listing.status_code == 200
            items = forged_listing.json()["data"]["items"]
            assert len(items) == 6, f"listing returned {len(items)} items"
            assert [item["subject"] for item in items].count("alpha") == 1
            revision = (
                await connection.execute(
                    select(WorkspaceRecord.id, WorkspaceRecord.payload).where(
                        WorkspaceRecord.tenant_id == actor.tenant_id,
                        WorkspaceRecord.kind == "revision",
                        WorkspaceRecord.payload["subject"].astext == "beta",
                    )
                )
            ).one()
            tampered = {**revision.payload, "digest": "00"}
            await connection.execute(
                update(WorkspaceRecord)
                .where(
                    WorkspaceRecord.tenant_id == actor.tenant_id,
                    WorkspaceRecord.kind == "revision",
                    WorkspaceRecord.id == revision.id,
                )
                .values(payload=tampered)
            )
            poisoned = await client.get(
                "/api/v1/knowledge/documents", params={"workspace_slug": slug}
            )
            assert poisoned.status_code == 409
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", count_statement)
