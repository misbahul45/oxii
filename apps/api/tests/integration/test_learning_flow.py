from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.learning.draft import DraftHypothesis
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.learning.verdict import ReviewHypothesis
from oxii.modules.workspace.operations import Context
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("role", ["analyst", "USER"])
async def test_learning_requires_completed_evidence_and_does_not_activate_policy(
    shop_factory,
    role,
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            now = datetime.now(UTC)
            actor = await shop.actor(role)
            if role == "USER":
                db.add(
                    WorkspaceMembership(tenant_id=actor.tenant_id, user_id=actor.user_id, role=role)
                )
                await BusinessOwnershipRepository().create_ownership(
                    db, tenant_id=actor.tenant_id, owner_user_id=actor.user_id
                )
            ctx = Context(db, actor, now)
            execution, metric = uuid4(), uuid4()
            await ctx.put(
                "execution",
                execution,
                {
                    "status": "completed",
                    "action_id": str(uuid4()),
                    "result": {"kind": "price_change"},
                    "proposal_version": 1,
                    "completed_at": (now - timedelta(days=4)).isoformat(),
                },
            )
            await ctx.put(
                "metric_snapshots",
                metric,
                {
                    "value": 43000,
                    "source_version": 1,
                    "timezone": "UTC",
                    "period_start": str(now.date() - timedelta(days=2)),
                    "period_end": str(now.date()),
                },
            )
            await shop.run("owner", SetPolicy, threshold=50000, expected_version=0)
            args = {"execution_id": execution, "metric_id": metric, "target": 45000}
            with pytest.raises(ForbiddenError):
                await shop.run("member", Evaluate, **args)
            result = await shop.run(role, Evaluate, **args)
            assert result["delta"] == -2000
            policy = await ctx.get("policy", actor.tenant_id)
            draft = await shop.run(
                role,
                DraftHypothesis,
                outcome_id=result["outcome_id"],
                expected_version=1,
                text="Evaluate a different price",
            )
            assert draft["metric_id"] == str(metric)
            assert draft["proposal_id"] == str((await ctx.get("execution", execution))["action_id"])
            assert draft["activation"] == "inactive"
            review = {"hypothesis_id": draft["hypothesis_id"], "decision": "accept"}
            with pytest.raises(ForbiddenError):
                await shop.run("owner", ReviewHypothesis, **review)
            key = str(uuid4())
            decision = await shop.run(role, ReviewHypothesis, key=key, **review)
            assert await shop.run(role, ReviewHypothesis, key=key, **review) == decision
            assert decision["reviewer_id"] == str(actor.user_id)
            audit = await ctx.get("hypothesis_review", UUID(draft["hypothesis_id"]))
            assert audit["decision"] == "accept"
            assert audit["outcome_id"] == draft["outcome_id"]
            assert audit["activation"] == "inactive"
            assert audit["reviewer_id"] == str(actor.user_id)
            assert await ctx.get("policy", actor.tenant_id) == policy
            with pytest.raises(ValueError):
                await shop.run(role, ReviewHypothesis, **review)
    finally:
        await engine.dispose()
