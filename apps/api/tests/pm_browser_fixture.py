import asyncio
from pathlib import Path
from uuid import uuid5

from sqlalchemy import select
from sqlalchemy.engine import make_url

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.security import hash_password
from oxii.modules.workspaces.models import WorkspaceMembership
from oxii.scripts.seed_workspace import seed_workspace


async def main() -> None:
    settings = get_settings()
    url = make_url(settings.database_url)
    if settings.app_env != AppEnv.DEVELOPMENT or url.host != "postgres" or url.database != "oxii":
        raise RuntimeError("Only the Docker development database is supported")
    contents = await asyncio.to_thread(Path("/workspace/.oxii-demo-credentials").read_text)
    credentials = dict(line.split("=", 1) for line in contents.splitlines() if "=" in line)
    password = credentials["OXII_DEMO_PASSWORD"]
    if not password:
        raise ValueError("Missing local demo password")
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine).begin() as db:
            tenant = await seed_workspace(db, "pm-evidence", hash_password(password))
            for role in ("owner", "manager", "editor", "analyst"):
                user = uuid5(tenant, role)
                existing = await db.scalar(
                    select(WorkspaceMembership).where(
                        WorkspaceMembership.tenant_id == tenant,
                        WorkspaceMembership.user_id == user,
                    )
                )
                if existing is None:
                    db.add(WorkspaceMembership(tenant_id=tenant, user_id=user, role=role))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
