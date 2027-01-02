from uuid import uuid4

import pytest
from sqlalchemy import text

from oxii.core.config import get_settings
from oxii.core.database import create_engine, create_session_factory


@pytest.mark.integration
async def test_reused_connection_does_not_keep_tenant_after_commit_or_rollback() -> None:
    engine = create_engine(get_settings(), pooled=True)
    factory = create_session_factory(engine)
    try:
        for commit in (True, False):
            async with factory() as session:
                pid = await session.scalar(text("select pg_backend_pid()"))
                tenant = str(uuid4())
                assert (
                    await session.scalar(
                        text("select set_config('app.tenant_id', :id, true)"), {"id": tenant}
                    )
                    == tenant
                )
                if commit:
                    await session.commit()
                else:
                    await session.rollback()
            async with factory() as other:
                assert await other.scalar(text("select pg_backend_pid()")) == pid
                assert not await other.scalar(text("select current_setting('app.tenant_id', true)"))
    finally:
        await engine.dispose()
