from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.execution.execute import Execute

TENANT = uuid4()
ACTION_ID = uuid4()
PRODUCT_ID = uuid4()
DECISION_ID = uuid4()
PROPOSER_ID = uuid4()
OPERATOR = Identity(uuid4(), TENANT, "operator@example.test", "operator", "session", uuid4())
APPROVER_ID = uuid4()
NOW = datetime.now(UTC)


def proposal_record(status: str = "approved", version: int = 2) -> dict[str, Any]:
    return {
        "tenant_id": str(TENANT),
        "workspace_slug": "shop",
        "kind": "price_change",
        "product_id": str(PRODUCT_ID),
        "amount": 15000,
        "reason": "Promo",
        "proposer_id": str(PROPOSER_ID),
        "original_amount": 18000,
        "original_version": 2,
        "status": status,
        "version": version,
        "policy_version": "3",
        "decision_id": str(DECISION_ID),
        "created_at": NOW.isoformat(),
    }


def decision_record(
    expires_at: datetime, proposal_version: int = 2, policy_version: str = "3"
) -> dict[str, Any]:
    return {
        "tenant_id": str(TENANT),
        "decision_id": str(DECISION_ID),
        "proposal_id": str(ACTION_ID),
        "proposal_version": proposal_version,
        "policy_version": policy_version,
        "proposer_id": str(PROPOSER_ID),
        "actor_id": str(APPROVER_ID),
        "decision": "approved",
        "expires_at": expires_at.isoformat(),
        "recorded_at": NOW.isoformat(),
    }


class FakeContext:
    def __init__(
        self, store: dict[tuple[str, str], dict[str, Any]], actor: Identity = OPERATOR
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        self.store = store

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

    async def verify_price(self, key: Any, amount: int, version: int) -> None:
        latest = await self.get("product_price", key)
        assert (latest["amount"], latest["version"]) == (amount, version)

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = {"tenant_id": str(self.actor.tenant_id), **value}


def default_store(decision: dict[str, Any] | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    if decision is None:
        decision = decision_record(NOW + timedelta(hours=1))
    store: dict[tuple[str, str], dict[str, Any]] = {
        ("action_proposal", str(ACTION_ID)): proposal_record(),
        ("policy", str(TENANT)): {"version": 3, "status": "active"},
        ("product_price", str(PRODUCT_ID)): {
            "tenant_id": str(TENANT),
            "product_id": str(PRODUCT_ID),
            "amount": 18000,
            "version": 2,
            "active": True,
        },
    }
    proposal = store[("action_proposal", str(ACTION_ID))]
    proposal["payload_sha256"] = price_payload_digest(proposal)
    decision["payload_sha256"] = proposal["payload_sha256"]
    store[("approval_decision", str(DECISION_ID))] = decision
    return store


@pytest.mark.parametrize("change", ["amount", "reason", "missing_digest"])
async def test_execution_requires_the_payload_approved_by_the_user(change: str) -> None:
    ctx = FakeContext(default_store())
    proposal = ctx.store[("action_proposal", str(ACTION_ID))]
    if change == "missing_digest":
        del ctx.store[("approval_decision", str(DECISION_ID))]["payload_sha256"]
    else:
        proposal[change] = 10000 if change == "amount" else "Changed"
        proposal["payload_sha256"] = price_payload_digest(proposal)
    with pytest.raises(ForbiddenError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(ctx)
    assert ctx.store[("product_price", str(PRODUCT_ID))]["amount"] == 18000


async def test_execute_applies_price_and_records_execution_for_fg24() -> None:
    ctx = FakeContext(default_store())
    result = await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(ctx)
    assert result["status"] == "completed"
    assert result["decision_id"] == str(DECISION_ID)
    assert result["policy_version"] == "3"
    assert result["result"]["from_amount"] == 18000
    assert result["result"]["to_amount"] == 15000
    assert result["steps"][0]["status"] == "completed"
    price = ctx.store[("product_price", str(PRODUCT_ID))]
    assert price["amount"] == 15000
    assert price["version"] == 3
    assert ctx.store[("action_proposal", str(ACTION_ID))]["status"] == "executed"
    execution = ctx.store[("execution", result["execution_id"])]
    assert execution["action_id"] == str(ACTION_ID)
    assert execution["proposal_version"] == 2
    assert execution["policy_version"] == "3"
    assert execution["status"] == "completed"
    assert execution["steps"] == result["steps"]


async def test_execute_rejects_missing_expired_or_stale_approval() -> None:
    empty = default_store()
    del empty[("approval_decision", str(DECISION_ID))]
    with pytest.raises(ForbiddenError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(FakeContext(empty))
    for changed in ("policy", "decision"):
        invalid = default_store()
        if changed == "policy":
            invalid[("policy", str(TENANT))]["version"] = 4
        else:
            invalid[("action_proposal", str(ACTION_ID))]["decision_id"] = str(uuid4())
        with pytest.raises(ForbiddenError):
            await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(FakeContext(invalid))
    expired = default_store(decision_record(NOW - timedelta(seconds=1)))
    with pytest.raises(ForbiddenError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(FakeContext(expired))
    stale = default_store(decision_record(NOW + timedelta(hours=1), proposal_version=1))
    with pytest.raises(ForbiddenError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(FakeContext(stale))
    unapproved = default_store()
    unapproved[("action_proposal", str(ACTION_ID))] = proposal_record(status="proposed")
    with pytest.raises(ValueError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(FakeContext(unapproved))
    viewer = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await Execute(workspace_slug="shop", action_id=ACTION_ID).apply(
            FakeContext(default_store(), actor=viewer)
        )
