from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.execution.retry import Retry

TENANT = uuid4()
EXECUTION_ID = uuid4()
PRODUCT_ID = uuid4()
DONE_ID = uuid4()
FAILED_ID = uuid4()
OPERATOR = Identity(uuid4(), TENANT, "operator@example.test", "operator", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
NOW = datetime.now(UTC)


def step_row(
    step_id: Any,
    status: str,
    attempts: int = 1,
    max_attempts: int = 3,
    lease_until: str | None = None,
) -> dict[str, Any]:
    return {
        "step_id": str(step_id),
        "name": "verify_price" if step_id == FAILED_ID else "apply_price_change",
        "status": status,
        "attempts": attempts,
        "max_attempts": max_attempts,
        "lease_until": lease_until,
    }


def execution_record(steps: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "tenant_id": str(TENANT),
        "execution_id": str(EXECUTION_ID),
        "workspace_slug": "shop",
        "action_id": str(uuid4()),
        "proposal_version": 2,
        "decision_id": str(uuid4()),
        "policy_version": "3",
        "actor_id": str(uuid4()),
        "status": "failed",
        "result": {"kind": "price_change", "product_id": str(PRODUCT_ID), "to_amount": 15000},
        "steps": steps,
        "created_at": NOW.isoformat(),
        "updated_at": NOW.isoformat(),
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

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = {"tenant_id": str(self.actor.tenant_id), **value}


def default_store(steps: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        ("execution", str(EXECUTION_ID)): execution_record(steps),
        ("product_price", str(PRODUCT_ID)): {"active": True, "amount": 15000},
    }


async def test_retry_resumes_only_the_failed_step() -> None:
    steps = [step_row(DONE_ID, "completed"), step_row(FAILED_ID, "failed")]
    ctx = FakeContext(default_store(steps))
    result = await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(ctx)
    assert result["status"] == "completed"
    by_id = {step["step_id"]: step for step in result["steps"]}
    assert by_id[str(DONE_ID)]["status"] == "completed"
    assert by_id[str(FAILED_ID)]["status"] == "completed"
    assert by_id[str(FAILED_ID)]["attempts"] == 2
    stored = ctx.store[("execution", str(EXECUTION_ID))]
    assert stored["status"] == "completed"
    assert stored["steps"] == result["steps"]


async def test_retry_rejects_replaced_price_even_when_amount_matches() -> None:
    store = default_store([step_row(DONE_ID, "completed"), step_row(FAILED_ID, "failed")])
    store[("execution", str(EXECUTION_ID))]["price_version"] = 2
    store[("product_price", str(PRODUCT_ID))]["version"] = 4
    with pytest.raises(ValueError, match="Price verification failed"):
        await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(FakeContext(store))


async def test_retry_rejects_ambiguous_lease_or_unauthorized_actor() -> None:
    two_failed = default_store([step_row(FAILED_ID, "failed"), step_row(uuid4(), "failed")])
    with pytest.raises(ValueError):
        await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(FakeContext(two_failed))
    lease_until = (NOW + timedelta(hours=1)).isoformat()
    leased = default_store(
        [step_row(DONE_ID, "completed"), step_row(FAILED_ID, "failed", lease_until=lease_until)]
    )
    with pytest.raises(ValueError):
        await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(FakeContext(leased))
    ok = default_store([step_row(FAILED_ID, "failed")])
    with pytest.raises(ForbiddenError):
        await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(
            FakeContext(ok, actor=VIEWER)
        )
    with pytest.raises(ForbiddenError):
        await Retry(workspace_slug="shop", execution_id=uuid4()).apply(FakeContext(ok))


async def test_permanent_or_uncertain_verification_is_not_retried() -> None:
    for failure in ("permanent", "unknown_effect"):
        failed = step_row(FAILED_ID, "failed")
        failed["failure_class"] = failure
        with pytest.raises(ValueError, match="retryable"):
            await Retry(workspace_slug="shop", execution_id=EXECUTION_ID).apply(
                FakeContext(default_store([failed]))
            )
