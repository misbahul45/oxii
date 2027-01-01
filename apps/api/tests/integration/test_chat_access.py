from dataclasses import replace
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.access import chat_context
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


async def test_chat_requires_verified_user_ownership_on_every_request(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.actor("USER")
            db.add(
                WorkspaceMembership(tenant_id=actor.tenant_id, user_id=actor.user_id, role="USER")
            )
            await db.flush()
            with pytest.raises(ForbiddenError):
                await chat_context(db, actor)
            repo = BusinessOwnershipRepository()
            await repo.create_ownership(db, tenant_id=actor.tenant_id, owner_user_id=actor.user_id)
            ctx = await chat_context(db, actor)
            assert ctx.actor == replace(actor, role="owner")
            await repo.record_conflict(
                db,
                user_id=actor.user_id,
                conflict_type="ambiguous_ownership",
                candidate_tenant_ids=[str(actor.tenant_id)],
                details={},
            )
            with pytest.raises(ForbiddenError):
                await chat_context(db, actor)
    finally:
        await engine.dispose()


async def test_business_and_actor_come_from_live_session(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.actor("owner")
            assert (await chat_context(db, actor)).actor.user_id == actor.user_id
            for unauthorized in (
                replace(actor, tenant_id=uuid4()),
                replace(actor, session_id=uuid4()),
                replace(await shop.actor("member"), role="owner"),
            ):
                with pytest.raises(ForbiddenError):
                    await chat_context(db, unauthorized)
    finally:
        await engine.dispose()
