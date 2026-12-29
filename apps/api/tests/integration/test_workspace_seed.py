from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.accounts.models import User
from oxii.scripts.seed_workspace import ROLES, seed_workspace


@pytest.mark.integration
async def test_workspace_seed_keeps_existing_logins_and_versions() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            slug = f"shop-{uuid4().hex}"
            tenant = await seed_workspace(db, slug, "first")
            assert await seed_workspace(db, slug, "second") == tenant
            users = list(await db.scalars(select(User).where(User.tenant_id == tenant)))
            assert len(users) == len(ROLES)
            assert {user.role for user in users} == set(ROLES)
            assert all(user.email_verified_at and user.password_hash == "first" for user in users)
    finally:
        await engine.dispose()
