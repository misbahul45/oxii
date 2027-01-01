from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.core.security import hash_password
from oxii.modules.accounts.models import User
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.cancel import Cancel
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.approvals.decision import ApproveDecision
from oxii.modules.approvals.reauth import Reauthenticate
from oxii.modules.audit.models import AuditLog
from oxii.modules.execution.execute import Execute
from oxii.modules.execution.retry import Retry
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.jobs.models import Job
from oxii.modules.workspace.operations import Context
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("executor", ["owner", "operator"])
async def test_approval_changes_price_only_once_and_retry_preserves_completed_effects(
    shop_factory,
    executor,
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            await shop.run("owner", SetPolicy, expected_version=0, threshold=20000)
            tenant = shop.tenant.id
            product = Product(tenant_id=tenant, sku="COF", name="Coffee")
            db.add(product)
            await db.flush()
            now = datetime.now(UTC)
            db.add(
                ProductPrice(
                    tenant_id=tenant,
                    product_id=product.id,
                    amount=18000,
                    effective_at=now - timedelta(days=1),
                )
            )
            await db.flush()
            args = dict(product_id=product.id, amount=15000, reason="Promo", expected_version=1)
            with pytest.raises(ForbiddenError):
                await shop.run("ADMIN", Propose, **args)
            ownership = BusinessOwnershipRepository()
            user = await shop.actor("USER")
            async with db.begin_nested() as unowned:
                db.add(WorkspaceMembership(tenant_id=tenant, user_id=user.user_id, role="USER"))
                await db.flush()
                with pytest.raises(ForbiddenError):
                    await shop.run("USER", Propose, **args)
                await unowned.rollback()
            async with db.begin_nested() as transaction:
                await ownership.create_ownership(db, tenant_id=tenant, owner_user_id=user.user_id)
                db.add(WorkspaceMembership(tenant_id=tenant, user_id=user.user_id, role="USER"))
                user_key = str(uuid4())
                user_proposal = await shop.run("USER", Propose, key=user_key, **args)
                assert user_proposal == await shop.run("USER", Propose, key=user_key, **args)
                assert user_proposal["status"] == "proposed"
                await transaction.rollback()
            await ownership.create_ownership(
                db, tenant_id=tenant, owner_user_id=(await shop.actor("owner")).user_id
            )
            async with db.begin_nested() as foreign:
                db.add(WorkspaceMembership(tenant_id=tenant, user_id=user.user_id, role="USER"))
                await db.flush()
                with pytest.raises(ForbiddenError):
                    await shop.run("USER", Propose, **args)
                await foreign.rollback()
            own = await shop.run("owner", Propose, **args)
            with pytest.raises(ForbiddenError):
                await shop.run("owner", Approve, action_id=own["action_id"], expected_version=1)
            withdrawn = await shop.run(
                "owner", Cancel, action_id=own["action_id"], expected_version=1, reason="Withdraw"
            )
            assert withdrawn["status"] == "cancelled"
            cancelled = await shop.run("manager", Propose, **args)
            cancel = dict(action_id=cancelled["action_id"], expected_version=1, reason="Typo")
            assert (await shop.run("manager", Cancel, **cancel))["status"] == "cancelled"
            with pytest.raises(ValueError):
                await shop.run(executor, Execute, action_id=cancelled["action_id"])
            proposal = await shop.run("manager", Propose, **args)
            action_id = proposal["action_id"]
            with pytest.raises(ForbiddenError):
                await shop.run("manager", Approve, action_id=action_id, expected_version=1)
            await shop.run("approver", Approve, action_id=action_id, expected_version=1)
            key = str(uuid4())
            result = await shop.run(executor, Execute, action_id=action_id, key=key)
            assert result == await shop.run(executor, Execute, action_id=action_id, key=key)
            with pytest.raises(ValueError):
                await shop.run(executor, Execute, action_id=action_id)
            ctx = Context(db, await shop.actor(executor), now)
            execution = UUID(result["execution_id"])
            job = await db.get(Job, execution)
            assert job and job.status == "completed" and job.tenant_id == tenant
            row = await ctx.get("execution", execution)
            assert row["steps"][1]["name"] == "verify_price"
            assert row["steps"][1]["status"] == "completed"
            row["steps"][1].update(status="failed", failure_class="transient")
            row["status"] = "failed"
            await ctx.put("execution", execution, row)
            retry = await shop.run(executor, Retry, execution_id=execution)
            assert retry["steps"][0] == result["steps"][0]
            assert retry["steps"][1]["status"] == "completed"
            assert retry["steps"][1]["attempts"] == 2
            prices = await db.scalars(
                select(ProductPrice.amount)
                .where(ProductPrice.product_id == product.id)
                .order_by(ProductPrice.effective_at)
            )
            assert list(prices) == [18000, 15000]
    finally:
        await engine.dispose()


async def test_verified_user_can_execute_only_an_independent_proposal(shop_factory, monkeypatch):
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.provision_user()
            await shop.run("USER", SetPolicy, threshold=10000, expected_version=0)
            product = Product(tenant_id=actor.tenant_id, sku="QA", name="Coffee")
            db.add(product)
            await db.flush()
            now = datetime.now(UTC)
            db.add(
                ProductPrice(
                    tenant_id=actor.tenant_id,
                    product_id=product.id,
                    amount=18000,
                    effective_at=now - timedelta(days=1),
                )
            )
            await db.flush()
            args = dict(product_id=product.id, amount=15000, expected_version=1, reason="Promo")
            independent = await shop.run("manager", Propose, **args)
            monkeypatch.setattr(get_settings(), "app_env", AppEnv.PRODUCTION)
            own = await shop.run("USER", Propose, **args)
            with pytest.raises(ForbiddenError):
                await shop.run("USER", Approve, action_id=own["action_id"], expected_version=1)
            cancelled = await shop.run(
                "USER", Cancel, action_id=own["action_id"], expected_version=1, reason="Withdraw"
            )
            assert cancelled["status"] == "cancelled"
            action = independent["action_id"]
            with pytest.raises(ForbiddenError):
                await shop.run("USER", Approve, action_id=action, expected_version=1)
            with pytest.raises(ForbiddenError):
                await shop.run("USER", ApproveDecision, action_id=action, expected_version=1)
            user = await db.get(User, actor.user_id)
            assert user is not None
            password = str(uuid4())
            user.password_hash = hash_password(password)
            await db.flush()
            auth_key = str(uuid4())
            grant = await shop.run("USER", Reauthenticate, key=auth_key, password=password)
            assert grant == await shop.run("USER", Reauthenticate, key=auth_key, password=password)
            receipts = await Context(db, actor, now).find("receipt", operation="Reauthenticate")
            assert len(receipts) == 1
            assert grant["reauth_token"] not in str(receipts)
            assert password not in str(receipts)
            await shop.run(
                "USER",
                ApproveDecision,
                action_id=action,
                expected_version=1,
                reviewed_sha256=(
                    await Context(db, actor, now).get("action_proposal", UUID(action))
                )["payload_sha256"],
                reauth_token=grant["reauth_token"],
            )
            details = (
                await db.scalars(
                    select(AuditLog.details).where(
                        AuditLog.tenant_id == actor.tenant_id,
                        AuditLog.user_id == actor.user_id,
                        AuditLog.action == "ApproveDecision",
                    )
                )
            ).one()
            assert details and details["event"] == "approval.approved.v1"
            assert details["version"] == 1 and details["correlation_id"]
            assert grant["reauth_token"] not in str(details)
            key = str(uuid4())
            from unittest.mock import AsyncMock

            with monkeypatch.context() as fault:
                fault.setattr(Context, "verify_price", AsyncMock(side_effect=TimeoutError))
                result = await shop.run("USER", Execute, action_id=action, key=key)
            assert result["status"] == "failed"
            assert result["steps"][1]["status"] == "failed"
            assert result == await shop.run("USER", Execute, action_id=action, key=key)
            execution_id = UUID(result["execution_id"])
            job = await db.get(Job, execution_id)
            assert job and job.status == "failed"
            retry = await shop.run("USER", Retry, execution_id=execution_id)
            assert retry["steps"][0] == result["steps"][0]
            assert retry["steps"][1]["status"] == "completed"
            await db.refresh(job)
            assert job.status == "completed"
            assert job.attempt_count == 2
            prices = await db.scalars(
                select(ProductPrice.amount)
                .where(
                    ProductPrice.tenant_id == actor.tenant_id, ProductPrice.product_id == product.id
                )
                .order_by(ProductPrice.effective_at)
            )
            assert list(prices) == [18000, 15000]
    finally:
        await engine.dispose()


async def test_user_confirmation_dispatches_one_price_effect(shop_factory) -> None:
    from unittest.mock import AsyncMock

    from oxii.modules.execution.confirmed import Decision, dispatch_price
    from oxii.modules.orchestration.context import ExecutionPolicy, JobIdentity, resolve_context
    from tests.unit.test_agent_context import (
        BUSINESS_ID,
        make_account,
        make_business,
        resolve_kwargs,
    )

    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.actor("owner")
            tenant = actor.tenant_id
            ctx = Context(db, actor, datetime.now(UTC))
            await shop.run("owner", SetPolicy, expected_version=0, threshold=20000)
            product = Product(tenant_id=tenant, sku="SALE", name="Coffee")
            db.add(product)
            await db.flush()
            db.add(
                ProductPrice(
                    tenant_id=tenant,
                    product_id=product.id,
                    amount=16000,
                    effective_at=ctx.now - timedelta(days=1),
                )
            )
            await db.flush()
            proposal = await shop.run(
                "manager",
                Propose,
                product_id=product.id,
                amount=15000,
                reason="Sale",
                expected_version=1,
            )
            action = UUID(proposal["action_id"])
            row = await ctx.get("action_proposal", action)
            job = JobIdentity(uuid4(), actor.user_id, tenant)
            access = await resolve_context(
                **resolve_kwargs(
                    authenticated_user_id=actor.user_id,
                    account=make_account(user_id=actor.user_id),
                    business=make_business(tenant_id=tenant, owner_user_id=actor.user_id),
                    job=job,
                    policy=ExecutionPolicy(frozenset({"ai.run", "execution.execute"})),
                )
            )
            resolve = AsyncMock(return_value=access)
            confirm = AsyncMock(
                return_value=Decision(
                    uuid4(),
                    action,
                    BUSINESS_ID,
                    1,
                    row["payload_sha256"],
                    "APPROVED",
                    actor.user_id,
                    ctx.now,
                    ctx.now + timedelta(hours=1),
                    "1",
                    True,
                )
            )
            first = await dispatch_price(ctx, job, action, resolve, confirm)
            replay = await dispatch_price(ctx, job, action, resolve, confirm)
            assert first["execution_id"] == replay["execution_id"]
            after = Context(db, actor, datetime.now(UTC))
            assert (await after.get("product_price", product.id))["version"] == 2
            confirm.assert_awaited_once_with(BUSINESS_ID, action)
    finally:
        await engine.dispose()
