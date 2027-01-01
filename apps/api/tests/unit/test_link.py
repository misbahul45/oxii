from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.knowledge_graph import link as link_module
from oxii.modules.knowledge_graph.link import Link

TENANT = uuid4()
EDITOR = Identity(uuid4(), TENANT, "editor@example.test", "editor", "session", uuid4())
PRODUCT_ID = uuid4()
VERSION_ID = uuid4()
DOCUMENT_ID = uuid4()
NOW = datetime.now(UTC)
DIGEST = "ab" * 32
SOURCE = {
    "version_id": str(VERSION_ID),
    "document_id": str(DOCUMENT_ID),
    "content": "knowledge",
    "subject": "product knowledge",
    "published_at": NOW.isoformat(),
    "digest": DIGEST,
}


class FakeContext:
    def __init__(
        self,
        actor: Identity = EDITOR,
        products: dict[UUID, dict] | None = None,
        archived: set[UUID] | None = None,
        sources: dict[UUID, dict] | None = None,
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        self.products = (
            products
            if products is not None
            else {PRODUCT_ID: {"id": str(PRODUCT_ID), "sku": "SKU-1"}}
        )
        self.archived = archived or set()
        self.sources = sources if sources is not None else {VERSION_ID: SOURCE}
        self.puts: list[tuple[str, UUID, dict]] = []
        self.required: list[tuple[str, ...]] = []

    def require(self, *roles: str) -> None:
        self.required.append(roles)
        if self.actor.role not in roles:
            raise ForbiddenError("Role denied")

    async def get(self, kind: str, key: UUID) -> dict:
        if kind == "product":
            record = self.products.get(key)
            if record is None:
                raise ForbiddenError("Product unavailable")
            return record
        raise ForbiddenError("Unknown kind")

    async def find(self, kind: str, **filters: str) -> list[dict]:
        if kind == "archived_product":
            product_id = UUID(filters["product_id"])
            return [{"product_id": filters["product_id"]}] if product_id in self.archived else []
        return []

    async def put(self, kind: str, key: UUID, value: dict) -> None:
        self.puts.append((kind, key, value))


async def fake_active_source(ctx: FakeContext, version_id: UUID) -> dict:
    try:
        return ctx.sources[version_id]
    except KeyError:
        raise ForbiddenError("Source unavailable") from None


@pytest.fixture(autouse=True)
def patch_active_source(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(link_module, "active_source", fake_active_source)


def make_command(**overrides: object) -> Link:
    return Link.model_validate(
        {"workspace_slug": "shop", "product_id": PRODUCT_ID, "version_id": VERSION_ID, **overrides}
    )


async def test_link_verifies_relationship_with_openable_evidence() -> None:
    ctx = FakeContext()
    result = await make_command().apply(ctx)
    assert result["status"] == "verified"
    assert result["product_id"] == str(PRODUCT_ID)
    assert result["version_id"] == str(VERSION_ID)
    assert result["document_id"] == str(DOCUMENT_ID)
    assert result["digest"] == DIGEST
    UUID(result["id"])
    json.dumps(result)
    assert ctx.required == [("editor", "owner")]
    assert len(ctx.puts) == 1
    kind, key, value = ctx.puts[0]
    assert kind == "knowledge_relationship"
    assert str(key) == result["id"]
    assert value["product_id"] == str(PRODUCT_ID)
    assert value["version_id"] == str(VERSION_ID)
    assert value["linked_by"] == str(ctx.actor.user_id)
    assert value["linked_at"] == NOW.isoformat()
    json.dumps(value)


async def test_link_rejects_archived_product_without_side_effects() -> None:
    ctx = FakeContext(archived={PRODUCT_ID})
    with pytest.raises(ValueError):
        await make_command().apply(ctx)
    assert ctx.puts == []


async def test_link_rejects_inaccessible_product_and_wrong_role() -> None:
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(products={}))
    member = Identity(uuid4(), TENANT, "member@example.test", "member", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(actor=member))


async def test_link_rejects_incomplete_source_provenance() -> None:
    for bad in ({"digest": "ab" * 16}, {"published_at": "2024-01-01T00:00:00"}):
        source = {**SOURCE, **bad}
        ctx = FakeContext(sources={VERSION_ID: source})
        with pytest.raises(ValueError):
            await make_command().apply(ctx)
        assert ctx.puts == []


async def test_link_rejects_unknown_source_version() -> None:
    ctx = FakeContext(sources={})
    with pytest.raises(ForbiddenError):
        await make_command().apply(ctx)
    assert ctx.puts == []


def test_link_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        make_command(bogus="x")
