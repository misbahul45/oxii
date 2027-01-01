from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.propose import Propose

TENANT = uuid4()
PRODUCT_ID = uuid4()
MANAGER = Identity(uuid4(), TENANT, "manager@example.test", "manager", "session", uuid4())
APPROVER = Identity(uuid4(), TENANT, "approver@example.test", "approver", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
NOW = datetime.now(UTC)


class FakeContext:
    def __init__(
        self, actor: Identity, store: dict[tuple[str, str], dict[str, Any]] | None = None
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        self.store = store if store is not None else default_store()

    def require(self, *roles: str) -> None:
        if self.actor.role not in roles:
            raise ForbiddenError("Role not allowed")

    async def get(self, kind: str, key: Any) -> dict[str, Any]:
        record = self.store.get((kind, str(key)))
        if record is None or record.get("tenant_id") not in (None, str(self.actor.tenant_id)):
            raise ForbiddenError("Record not found in tenant")
        return dict(record)

    async def find(self, kind: str, **filters: str) -> list[dict[str, Any]]:
        found = []
        for (store_kind, _key), record in self.store.items():
            if store_kind != kind:
                continue
            if record.get("tenant_id") not in (None, str(self.actor.tenant_id)):
                continue
            if all(str(record.get(field)) == str(value) for field, value in filters.items()):
                found.append(dict(record))
        return found

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = {"tenant_id": str(self.actor.tenant_id), **value}


def default_store() -> dict[tuple[str, str], dict[str, Any]]:
    return {
        ("workspace_grant", str(MANAGER.user_id)): {
            "tenant_id": str(TENANT),
            "workspace_slug": "shop",
            "actor_id": str(MANAGER.user_id),
            "membership_role": "manager",
            "membership_status": "active",
        },
        ("product_price", str(PRODUCT_ID)): {
            "tenant_id": str(TENANT),
            "product_id": str(PRODUCT_ID),
            "amount": 18000,
            "version": 2,
            "active": True,
        },
        ("policy", str(TENANT)): {
            "tenant_id": str(TENANT),
            "version": "3",
            "status": "active",
            "threshold": 1000000,
        },
    }


def propose_cmd(**overrides: Any) -> Propose:
    params: dict[str, Any] = {
        "workspace_slug": "shop",
        "product_id": PRODUCT_ID,
        "amount": 15000,
        "reason": "Promo",
        "expected_version": 2,
    }
    params.update(overrides)
    return Propose(**params)


async def _propose(ctx: FakeContext) -> str:
    result = await propose_cmd().apply(ctx)
    return str(result["action_id"])


async def test_propose_creates_versioned_proposal_without_touching_price() -> None:
    ctx = FakeContext(MANAGER)
    result = await propose_cmd(reason=" Promo ").apply(ctx)
    assert result["status"] == "proposed"
    assert result["version"] == 1
    assert result["amount"] == 15000
    assert result["reason"] == "Promo"
    assert result["policy_version"] == "3"
    stored = ctx.store[("action_proposal", result["action_id"])]
    from oxii.modules.actions.propose import price_payload_digest

    assert stored["payload_sha256"] == price_payload_digest(stored)
    assert price_payload_digest({**stored, "amount": 1}) != stored["payload_sha256"]
    assert price_payload_digest({**stored, "status": "approved"}) == stored["payload_sha256"]
    assert stored["status"] == "proposed"
    assert stored["proposer_id"] == str(MANAGER.user_id)
    assert ctx.store[("product_price", str(PRODUCT_ID))]["amount"] == 18000


async def test_propose_rejects_stale_version_and_unauthorized_actor() -> None:
    ctx = FakeContext(MANAGER)
    with pytest.raises(ValueError):
        await propose_cmd(expected_version=1).apply(ctx)
    with pytest.raises(ValueError):
        await propose_cmd(amount=-1).apply(ctx)
    with pytest.raises(ForbiddenError):
        await propose_cmd().apply(FakeContext(VIEWER))


async def test_policy_threshold_requires_owner() -> None:
    ctx = FakeContext(MANAGER)
    action = await propose_cmd(amount=1000000).apply(ctx)
    command = Approve(workspace_slug="shop", action_id=action["action_id"], expected_version=1)
    with pytest.raises(ForbiddenError):
        await command.apply(FakeContext(APPROVER, ctx.store))
    owner = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
    assert (await command.apply(FakeContext(owner, ctx.store)))["status"] == "approved"


async def test_approve_binds_separate_approver_version_and_policy() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    result = await Approve(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
        FakeContext(APPROVER, ctx.store)
    )
    assert result["status"] == "approved"
    assert result["proposal_version"] == 1
    assert result["policy_version"] == "3"
    assert result["approver_id"] == str(APPROVER.user_id)
    decision = ctx.store[("approval_decision", result["decision_id"])]
    assert decision["proposal_id"] == action_id
    assert decision["decision"] == "approved"
    assert decision["actor_id"] == str(APPROVER.user_id)
    assert decision["payload_sha256"] == ctx.store[("action_proposal", action_id)]["payload_sha256"]
    assert ctx.store[("action_proposal", action_id)]["status"] == "approved"


@pytest.mark.parametrize("missing", [True, False])
async def test_approval_rejects_a_changed_payload(missing: bool) -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    ctx.store[("action_proposal", action_id)]["reason"] = "Changed"
    if missing:
        del ctx.store[("action_proposal", action_id)]["reason"]
    with pytest.raises(ForbiddenError):
        await Approve(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(APPROVER, ctx.store)
        )


async def test_approve_rejects_self_approval_and_stale_version() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    with pytest.raises(ForbiddenError):
        await Approve(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(MANAGER, ctx.store)
        )
    with pytest.raises(ValueError):
        await Approve(workspace_slug="shop", action_id=action_id, expected_version=2).apply(
            FakeContext(APPROVER, ctx.store)
        )
