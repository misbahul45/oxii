import asyncio

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from sqlalchemy.engine import make_url

from oxii.core.config import AppEnv, get_settings


async def setup() -> None:
    settings = get_settings()
    if (
        settings.app_env is not AppEnv.DEVELOPMENT
        or make_url(settings.database_direct_url).host not in {"postgres", "localhost", "127.0.0.1"}
    ):
        raise RuntimeError("Checkpoint setup is restricted to a local development database")
    async with AsyncPostgresSaver.from_conn_string(settings.database_direct_url) as checkpointer:
        await checkpointer.setup()


if __name__ == "__main__":
    asyncio.run(setup())
