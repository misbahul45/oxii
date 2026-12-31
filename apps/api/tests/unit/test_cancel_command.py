from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.cancel import Cancel

TENANT = uuid4()
ACTION_ID = uuid4()
MANAGER = Identity(uuid4(), TENANT, "manager@example.test", "manager", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
NOW = datetime.now(UTC)


def proposal_record(status: str = "proposed") -> dict[str, Any]:
    return {
        "tenant_id": str(TENANT),
        "workspace_slug": "shop",
        "kind": "price_change",
        "product_id": str(uuid4()),
        "amount": 15000,
        "reason": "Promo",
        "proposer_id": str(uuid4()),
        "original_amount": 18000,
        "original_version": 2,
        "status": status,
        "version": 3,
        "policy_version": "3",
        "actor_id": None,
        "cancel_reason": None,
        "recorded_at": None,
        "created_at": NOW.isoformat(),
    }


class FakeContext:
    def __init__(
        self, actor: Identity, store: dict[tuple[str, str], dict[str, Any]] | None = None
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        if store is None:
            store = {("action_proposal", str(ACTION_ID)): proposal_record()}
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

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = {"tenant_id": str(self.actor.tenant_id), **value}


def cancel_cmd(**overrides: Any) -> Cancel:
    params: dict[str, Any] = {
        "workspace_slug": "shop",
        "action_id": ACTION_ID,
        "expected_version": 3,
        "reason": "Nope",
    }
    params.update(overrides)
    return Cancel(**params)


async def test_cancel_marks_proposal_cancelled_and_is_idempotent() -> None:
    ctx = FakeContext(MANAGER)
    result = await cancel_cmd(reason=" Reviewed ").apply(ctx)
    assert result["status"] == "cancelled"
    assert result["version"] == 3
    assert result["actor_id"] == str(MANAGER.user_id)
    assert result["reason"] == "Reviewed"
    assert result["recorded_at"] == NOW.isoformat()
    stored = ctx.store[("action_proposal", str(ACTION_ID))]
    assert stored["status"] == "cancelled"
    assert ctx.store[("action_cancellation", str(ACTION_ID))]["reason"] == "Reviewed"
    again = await cancel_cmd(reason="Reviewed").apply(ctx)
    assert again["status"] == "cancelled"


async def test_cancel_rejects_closed_stale_or_unauthorized_requests() -> None:
    closed = FakeContext(
        MANAGER, {("action_proposal", str(ACTION_ID)): proposal_record(status="approved")}
    )
    with pytest.raises(ValueError):
        await cancel_cmd().apply(closed)
    with pytest.raises(ValueError):
        await cancel_cmd(expected_version=2).apply(FakeContext(MANAGER))
    with pytest.raises(ForbiddenError):
        await cancel_cmd().apply(FakeContext(VIEWER))
    with pytest.raises(ForbiddenError):
        await cancel_cmd(action_id=uuid4()).apply(FakeContext(MANAGER))
