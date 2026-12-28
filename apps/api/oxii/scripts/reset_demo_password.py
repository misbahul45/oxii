from __future__ import annotations

import asyncio
import os
import secrets
import tempfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.engine import make_url

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.security import hash_password
from oxii.modules.accounts.models import Tenant, User

API_ENV = Path(__file__).resolve().parents[2] / ".env"
CREDENTIALS = Path(__file__).resolve().parents[4] / ".oxii-demo-credentials"


def write_private(path: Path, text: str) -> None:
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            os.fchmod(output.fileno(), 0o600)
            output.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


async def reset() -> None:
    settings = get_settings()
    database = make_url(settings.database_url)
    if (
        settings.app_env is not AppEnv.DEVELOPMENT
        or database.host != "postgres"
        or database.port != 5432
        or database.database != "oxii"
        or database.username != "oxii"
    ):
        raise RuntimeError("Password reset requires the Docker development database")
    api_env = API_ENV
    credentials = CREDENTIALS
    original_env = api_env.read_text(encoding="utf-8")
    original_credentials = credentials.read_text(encoding="utf-8") if credentials.exists() else None
    password = secrets.token_urlsafe(24)
    password_hash = hash_password(password)
    lines = original_env.splitlines()
    if sum(line.startswith("DEMO_PASSWORD_HASH=") for line in lines) != 1:
        raise RuntimeError("Expected exactly one DEMO_PASSWORD_HASH entry")
    updated_env = (
        "\n".join(
            f"DEMO_PASSWORD_HASH={password_hash}"
            if line.startswith("DEMO_PASSWORD_HASH=")
            else line
            for line in lines
        )
        + "\n"
    )
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine)() as session, session.begin():
            result = await session.execute(
                select(User)
                .join(Tenant, User.tenant_id == Tenant.id)
                .where(User.email == settings.demo_email, Tenant.slug == "oxii-demo")
                .with_for_update()
            )
            user = result.scalar_one_or_none()
            if user is None:
                raise RuntimeError("Demo user was not found")
            user.password_hash = password_hash
            await session.flush()
            write_private(api_env, updated_env)
            write_private(
                credentials,
                f"OXII_DEMO_EMAIL={settings.demo_email}\nOXII_DEMO_PASSWORD={password}\n",
            )
    except Exception:
        write_private(api_env, original_env)
        if original_credentials is not None:
            write_private(credentials, original_credentials)
        elif credentials.exists():
            credentials.unlink()
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(reset())
