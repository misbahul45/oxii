from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.actions.policy import ActivatePolicy, SetPolicy
from oxii.modules.actions.propose import Propose, price_payload_digest
from oxii.modules.approvals.decision import ApproveDecision
from oxii.modules.approvals.revision import RequestRevision, RevisionState, request_revision

TENANT = uuid4()
OTHER_TENANT = uuid4()
PRODUCT_ID = uuid4()
MANAGER = Identity(uuid4(), TENANT, "manager@example.test", "manager", "session", uuid4())
APPROVER = Identity(uuid4(), TENANT, "approver@example.test", "approver", "session", uuid4())
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
OUTSIDER = Identity(uuid4(), OTHER_TENANT, "outsider@example.test", "owner", "session", uuid4())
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

    async def lookup(self, kind: str, key: Any) -> dict[str, Any] | None:
        record = self.store.get((kind, str(key)))
        if record is None or record.get("tenant_id") not in (None, str(self.actor.tenant_id)):
            return None
        return dict(record)

    async def get(self, kind: str, key: Any) -> dict[str, Any]:
        record = await self.lookup(kind, key)
        if record is None:
            raise ForbiddenError("Record not found in tenant")
        return record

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
        ("product_price", str(PRODUCT_ID)): {
            "tenant_id": str(TENANT),
            "product_id": str(PRODUCT_ID),
            "amount": 18000,
            "version": 2,
            "active": True,
        },
        ("policy", str(TENANT)): {
            "tenant_id": str(TENANT),
            "version": 3,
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


async def _propose(ctx: FakeContext, **overrides: Any) -> str:
    result = await propose_cmd(**overrides).apply(ctx)
    return str(result["action_id"])


async def test_reject_and_bind_to_reviewed_digest() -> None:
    proposer = FakeContext(MANAGER)
    key = await _propose(proposer)
    ctx = FakeContext(OWNER, proposer.store)
    payload = ctx.store[("action_proposal", key)]
    fields = dict(workspace_slug="shop", action_id=key, expected_version=1)
    with pytest.raises(ForbiddenError):
        await ApproveDecision(**fields, reviewed_sha256="0" * 64).apply(ctx)
    assert payload["status"] == "proposed"
    with pytest.raises(ValueError):
        await ApproveDecision(**fields, decision="rejected", rejection_reason="   ").apply(ctx)
    with pytest.raises(ValueError):
        await ApproveDecision(**fields, decision="rejected").apply(ctx)
    result = await ApproveDecision(
        **fields,
        reviewed_sha256=payload["payload_sha256"],
        decision="rejected",
        rejection_reason="  Harga terlalu rendah  ",
    ).apply(ctx)
    assert result["status"] == "rejected"
    assert (
        ctx.store[("approval_decision", result["decision_id"])]["rejection_reason"]
        == "Harga terlalu rendah"
    )
    assert ctx.store[("action_proposal", key)]["rejection_reason"] == "Harga terlalu rendah"
    assert ctx.store[("action_proposal", key)]["status"] == "rejected"
    with pytest.raises(ValueError):
        await ApproveDecision(**fields).apply(ctx)


async def test_approve_decision_binds_independent_approver_version_and_policy() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    result = await ApproveDecision(
        workspace_slug="shop", action_id=action_id, expected_version=1
    ).apply(FakeContext(APPROVER, ctx.store))
    assert result["status"] == "approved"
    assert result["proposal_version"] == 1
    assert result["policy_version"] == "3"
    assert result["high_risk"] is False
    assert result["reauthenticated"] is False
    assert result["approver_id"] == str(APPROVER.user_id)
    decision = ctx.store[("approval_decision", result["decision_id"])]
    assert decision["decision"] == "approved"
    assert decision["actor_id"] == str(APPROVER.user_id)
    assert decision["reauthenticated"] is False
    assert decision["payload_sha256"] == price_payload_digest(
        ctx.store[("action_proposal", action_id)]
    )
    assert ctx.store[("action_proposal", action_id)]["status"] == "approved"


async def test_approve_decision_rejects_self_approval_stale_version_and_changed_payload() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    with pytest.raises(ForbiddenError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(MANAGER, ctx.store)
        )
    with pytest.raises(ValueError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=2).apply(
            FakeContext(APPROVER, ctx.store)
        )
    ctx.store[("action_proposal", action_id)]["amount"] = 1
    with pytest.raises(ForbiddenError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(APPROVER, ctx.store)
        )


async def test_approve_decision_requires_role_and_reauth_for_high_risk() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx, amount=1000000)
    with pytest.raises(ForbiddenError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(VIEWER, ctx.store)
        )
    with pytest.raises(ForbiddenError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(APPROVER, ctx.store)
        )
    with pytest.raises(ForbiddenError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(OWNER, ctx.store)
        )


async def test_approve_decision_rejects_mismatched_policy_version() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    ctx.store[("policy", str(TENANT))]["version"] = 4
    with pytest.raises(ValueError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(APPROVER, ctx.store)
        )


def _revision_state(**overrides: Any) -> RevisionState:
    params: dict[str, Any] = {
        "tenant_id": TENANT,
        "proposal_id": uuid4(),
        "proposal_version": 2,
        "status": "proposed",
        "proposer_id": MANAGER.user_id,
    }
    params.update(overrides)
    return RevisionState(**params)


def test_request_revision_moves_proposal_to_revision_with_source_version() -> None:
    result = request_revision(_revision_state(), OWNER, 2, "  Harga terlalu rendah  ", NOW)
    assert result.status == "revision"
    assert result.reason == "Harga terlalu rendah"
    assert result.source_version == 2
    assert result.actor_id == OWNER.user_id
    assert result.recorded_at == NOW


def test_request_revision_replay_is_idempotent() -> None:
    first = request_revision(_revision_state(), OWNER, 2, "Perbaiki", NOW)
    again = request_revision(first, OWNER, 2, "Perbaiki", NOW)
    assert again is first


@pytest.mark.parametrize(
    "actor,expected_version,reason,status",
    [
        (OUTSIDER, 2, "ok", "proposed"),
        (APPROVER, 1, "ok", "proposed"),
        (VIEWER, 2, "ok", "proposed"),
        (OWNER, 2, "   ", "proposed"),
        (OWNER, 2, "ok", "approved"),
        (MANAGER, 2, "ok", "proposed"),
    ],
)
def test_request_revision_rejects_invalid_transitions(
    actor: Identity, expected_version: int, reason: str, status: str
) -> None:
    item = _revision_state(status=status)
    with pytest.raises((ForbiddenError, ValueError)):
        request_revision(item, actor, expected_version, reason, NOW)


async def test_request_revision_command_records_decision_and_source_version() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    result = await RequestRevision(
        workspace_slug="shop", action_id=action_id, expected_version=1, reason="Tambah diskon"
    ).apply(FakeContext(OWNER, ctx.store))
    assert result["status"] == "revision"
    assert result["source_version"] == 1
    assert result["reason"] == "Tambah diskon"
    stored = ctx.store[("action_proposal", action_id)]
    assert stored["status"] == "revision"
    assert stored["revision_reason"] == "Tambah diskon"
    assert stored["source_version"] == 1
    decision = ctx.store[("approval_decision", result["decision_id"])]
    assert decision["decision"] == "revision_requested"
    assert decision["proposal_id"] == action_id
    assert decision["actor_id"] == str(OWNER.user_id)
    with pytest.raises(ValueError):
        await ApproveDecision(workspace_slug="shop", action_id=action_id, expected_version=1).apply(
            FakeContext(OWNER, ctx.store)
        )


async def test_request_revision_command_rejects_outsider_and_stale_version() -> None:
    ctx = FakeContext(MANAGER)
    action_id = await _propose(ctx)
    with pytest.raises(ForbiddenError):
        await RequestRevision(
            workspace_slug="shop", action_id=action_id, expected_version=1, reason="ok"
        ).apply(FakeContext(OUTSIDER, ctx.store))
    with pytest.raises(ValueError):
        await RequestRevision(
            workspace_slug="shop", action_id=action_id, expected_version=9, reason="ok"
        ).apply(FakeContext(OWNER, ctx.store))
    assert ctx.store[("action_proposal", action_id)]["status"] == "proposed"


def empty_store() -> dict[tuple[str, str], dict[str, Any]]:
    return {}


async def test_set_policy_records_revision_and_supersedes_previous() -> None:
    ctx = FakeContext(OWNER, empty_store())
    first = await SetPolicy(workspace_slug="shop", threshold=500, expected_version=0).apply(ctx)
    assert first["version"] == 1
    assert first["status"] == "active"
    revisions = await ctx.find("policy_revision")
    assert len(revisions) == 1
    assert revisions[0]["status"] == "active"
    assert revisions[0]["version"] == 1
    second = await SetPolicy(workspace_slug="shop", threshold=900, expected_version=1).apply(ctx)
    assert second["version"] == 2
    revisions = await ctx.find("policy_revision")
    by_version = {row["version"]: row for row in revisions}
    assert by_version[1]["status"] == "superseded"
    assert by_version[2]["status"] == "active"


async def test_activate_policy_switches_active_revision_and_keeps_history() -> None:
    ctx = FakeContext(OWNER, empty_store())
    await SetPolicy(workspace_slug="shop", threshold=500, expected_version=0).apply(ctx)
    await SetPolicy(workspace_slug="shop", threshold=900, expected_version=1).apply(ctx)
    revisions = {row["version"]: row for row in await ctx.find("policy_revision")}
    first_id = UUID(revisions[1]["revision_id"])
    result = await ActivatePolicy(
        workspace_slug="shop", policy_id=first_id, expected_version=1
    ).apply(ctx)
    assert result["version"] == 1
    assert result["threshold"] == 500
    assert result["revision_id"] == str(first_id)
    after = {row["version"]: row for row in await ctx.find("policy_revision")}
    assert after[1]["status"] == "active"
    assert after[2]["status"] == "superseded"
    latest = await SetPolicy(workspace_slug="shop", threshold=1200, expected_version=1).apply(ctx)
    assert latest["version"] == 3
    assert len({row["version"] for row in await ctx.find("policy_revision")}) == 3


async def test_activate_policy_rejects_invalid_or_stale_revision() -> None:
    ctx = FakeContext(OWNER, empty_store())
    await SetPolicy(workspace_slug="shop", threshold=500, expected_version=0).apply(ctx)
    revision = (await ctx.find("policy_revision"))[0]
    revision_id = UUID(revision["revision_id"])
    with pytest.raises(ValueError):
        await ActivatePolicy(
            workspace_slug="shop", policy_id=revision_id, expected_version=2
        ).apply(ctx)
    ctx.store[("policy_revision", str(revision_id))]["threshold"] = -5
    with pytest.raises(ValueError):
        await ActivatePolicy(
            workspace_slug="shop", policy_id=revision_id, expected_version=1
        ).apply(ctx)
    with pytest.raises(ForbiddenError):
        await ActivatePolicy(workspace_slug="shop", policy_id=uuid4(), expected_version=1).apply(
            ctx
        )
    with pytest.raises(ForbiddenError):
        await ActivatePolicy(
            workspace_slug="shop", policy_id=revision_id, expected_version=1
        ).apply(FakeContext(MANAGER, ctx.store))
    assert (await ctx.get("policy", TENANT))["version"] == 1
