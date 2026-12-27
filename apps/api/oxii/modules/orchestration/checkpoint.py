"""LangGraph checkpointer wiring for PostgreSQL."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Protocol

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


class CheckpointerFactory(Protocol):
    @asynccontextmanager
    def session(self) -> AsyncIterator[BaseCheckpointSaver[Any]]: ...


class PostgresCheckpointerFactory:
    def __init__(self, *, direct_database_url: str) -> None:
        self._direct_database_url = direct_database_url

    @asynccontextmanager
    async def session(self) -> AsyncIterator[BaseCheckpointSaver[Any]]:
        async with AsyncPostgresSaver.from_conn_string(
            self._direct_database_url
        ) as checkpointer:
            yield checkpointer
