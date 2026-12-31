from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.execution.confirmed import Decision, authorize_price
from oxii.modules.orchestration.context import ExecutionPolicy, resolve_context
from tests.unit.test_agent_context import AUTH_USER, BUSINESS_ID, NOW, TENANT, resolve_kwargs


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "changed",
        "expired",
        "canceled",
        "foreign",
        "admin",
        "policy",
        "pending",
        "risk",
        "revoked",
        "wrong_action",
        "stale",
    ],
)
async def test_confirmation_is_bound_to_business_user_and_effect(case: str) -> None:
    action = uuid4()
    ctx = await resolve_context(
        **resolve_kwargs(policy=ExecutionPolicy(frozenset({"ai.run", "execution.execute"})))
    )
    record = {
        "tenant_id": str(TENANT),
        "kind": "price_change",
        "product_id": str(uuid4()),
        "amount": 30000,
        "original_amount": 10000,
        "original_version": 1,
        "reason": "Price update",
        "version": 2,
        "policy_version": "3",
        "status": "proposed",
    }
    record["payload_sha256"] = price_payload_digest(record)
    decision = Decision(
        approval_id=uuid4(),
        proposal_id=action,
        business_id=BUSINESS_ID,
        version=2,
        payload_sha256=record["payload_sha256"],
        decision="APPROVED",
        decided_by_account_id=AUTH_USER,
        decided_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        policy_version="3",
        reauthenticated=True,
    )
    policy = {"version": 3, "status": "active", "threshold": 20000}
    if case == "valid":
        assert authorize_price(ctx, action, record, decision, policy, NOW) == decision.approval_id
        return
    if case == "changed":
        record["amount"] = 31000
    elif case == "expired":
        decision = replace(decision, expires_at=NOW)
    elif case == "canceled":
        record["status"] = "cancelled"
    elif case == "foreign":
        decision = replace(decision, business_id=uuid4())
    elif case == "admin":
        decision = replace(decision, decided_by_account_id=uuid4())
    elif case == "policy":
        policy["version"] = 4
    elif case == "pending":
        decision = replace(decision, decision="PENDING")
    elif case == "risk":
        decision = replace(decision, reauthenticated=False)
    elif case == "revoked":
        ctx = replace(ctx, account_status="SUSPENDED")
    elif case == "wrong_action":
        decision = replace(decision, proposal_id=uuid4())
    else:
        decision = replace(decision, version=1)
    with pytest.raises(ForbiddenError):
        authorize_price(ctx, action, record, decision, policy, NOW)
