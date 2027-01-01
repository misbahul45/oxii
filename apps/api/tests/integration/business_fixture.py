import asyncio
import secrets
from pathlib import Path
from tempfile import mkdtemp

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine
from oxii.core.security import hash_password
from oxii.modules.accounts.models import User
from oxii.modules.workspace.operations import ConfigureWorkspace
from tests.integration.workspace_case import Shop


async def create_fixture() -> Path:
    settings = get_settings()
    url = make_url(settings.database_url)
    if settings.app_env != AppEnv.DEVELOPMENT or url.host != "postgres" or url.database != "oxii":
        raise RuntimeError("Requires the local Docker development database")
    engine = create_engine(settings)
    try:
        async with AsyncSession(engine) as db, db.begin():
            shop = Shop(db)
            actor = await shop.provision_user()
            user = await db.get(User, actor.user_id)
            if user is None:
                raise RuntimeError("Missing fixture user")
            password = secrets.token_urlsafe(30)
            user.password_hash = hash_password(password)
            await shop.run("USER", ConfigureWorkspace, timezone="Asia/Jakarta")
            path = Path(mkdtemp(prefix="oxii-business-")) / "credentials"
            path.touch(mode=0o600, exist_ok=False)
            path.write_text(
                f"OXII_DEMO_EMAIL={actor.email}\nOXII_DEMO_PASSWORD={password}\n",
                encoding="utf-8",
            )
        return path
    finally:
        await engine.dispose()


if __name__ == "__main__":
    print(asyncio.run(create_fixture()))
