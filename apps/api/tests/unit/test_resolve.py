from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.knowledge_graph import resolve as resolve_module
from oxii.modules.knowledge_graph.resolve import Resolve

TENANT = uuid4()
EDITOR = Identity(uuid4(), TENANT, "editor@example.test", "editor", "session", uuid4())
VERSION_ID = uuid4()
DOCUMENT_ID = uuid4()
CANDIDATE_A = uuid4()
CANDIDATE_B = uuid4()
NOW = datetime.now(UTC)
DIGEST = "cd" * 32
SOURCE = {
    "version_id": str(VERSION_ID),
    "document_id": str(DOCUMENT_ID),
    "content": "knowledge",
    "subject": "product knowledge",
    "published_at": NOW.isoformat(),
    "digest": DIGEST,
}
PRODUCTS = {
    CANDIDATE_A: {"id": str(CANDIDATE_A), "sku": "SKU-A"},
    CANDIDATE_B: {"id": str(CANDIDATE_B), "sku": "SKU-B"},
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
        self.products = products if products is not None else dict(PRODUCTS)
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
    monkeypatch.setattr(resolve_module, "active_source", fake_active_source)


def make_command(**overrides: object) -> Resolve:
    return Resolve.model_validate(
        {
            "workspace_slug": "shop",
            "version_id": VERSION_ID,
            "candidate_ids": [CANDIDATE_A, CANDIDATE_B],
            "selected_id": CANDIDATE_A,
            **overrides,
        }
    )


async def test_resolve_creates_link_after_identity_and_evidence_confirmed() -> None:
    ctx = FakeContext()
    result = await make_command().apply(ctx)
    assert result["status"] == "resolved"
    assert result["product_id"] == str(CANDIDATE_A)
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
    assert value["resolved_by"] == str(ctx.actor.user_id)
    assert value["candidates"] == [str(CANDIDATE_A), str(CANDIDATE_B)]
    assert value["product_id"] == str(CANDIDATE_A)
    assert value["version_id"] == str(VERSION_ID)
    json.dumps(value)


async def test_resolve_rejects_indistinguishable_candidates_without_side_effects() -> None:
    products = {
        CANDIDATE_A: {"id": str(CANDIDATE_A), "sku": "SAME"},
        CANDIDATE_B: {"id": str(CANDIDATE_B), "sku": "SAME"},
    }
    ctx = FakeContext(products=products)
    with pytest.raises(ValueError):
        await make_command().apply(ctx)
    assert ctx.puts == []


async def test_resolve_rejects_unknown_selection_and_archived_candidate() -> None:
    with pytest.raises(ValueError):
        await make_command(selected_id=uuid4()).apply(FakeContext())
    ctx = FakeContext(archived={CANDIDATE_B})
    with pytest.raises(ForbiddenError):
        await make_command().apply(ctx)
    assert ctx.puts == []


async def test_resolve_rejects_inaccessible_candidate_and_wrong_role() -> None:
    with pytest.raises(ForbiddenError):
        await make_command().apply(FakeContext(products={CANDIDATE_A: PRODUCTS[CANDIDATE_A]}))
    for role in ("member", "ADMIN", "manager", "USER"):
        actor = Identity(uuid4(), TENANT, "denied@example.test", role, "session", uuid4())
        ctx = FakeContext(actor=actor)
        with pytest.raises(ForbiddenError):
            await make_command().apply(ctx)
        assert ctx.puts == []


async def test_resolve_rejects_incomplete_source_provenance() -> None:
    source = {**SOURCE, "digest": "cd" * 16}
    ctx = FakeContext(sources={VERSION_ID: source})
    with pytest.raises(ValueError):
        await make_command().apply(ctx)
    assert ctx.puts == []


def test_resolve_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        make_command(bogus="x")
