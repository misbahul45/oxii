from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.accounts.models import User
from oxii.scripts.seed_demo import ensure_demo_user


@pytest.mark.integration
@pytest.mark.asyncio
async def test_seed_is_idempotent_and_preserves_existing_password() -> None:
    engine = create_engine(get_settings())
    email = f"{uuid4()}@example.test"
    slug = f"test-{uuid4()}"
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(bind=connection, expire_on_commit=False) as session:
            await ensure_demo_user(session, email=email, password_hash="first", tenant_slug=slug)
            await ensure_demo_user(session, email=email, password_hash="second", tenant_slug=slug)
            users = (await session.execute(select(User).where(User.email == email))).scalars().all()
            assert len(users) == 1
            assert users[0].password_hash == "first"
        await transaction.rollback()
    await engine.dispose()
