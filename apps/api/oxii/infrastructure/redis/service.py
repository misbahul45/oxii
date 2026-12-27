"""Redis abstraction supporting local redis-py and Upstash REST clients.

Every key carries the environment and tenant namespace; every write requires an
explicit TTL. PostgreSQL remains authoritative for business state.
"""

from __future__ import annotations

import uuid
from typing import Any, Protocol

import orjson
import redis.asyncio as redis_asyncio
from upstash_redis.asyncio import Redis as UpstashAsyncRedis

from oxii.core.config import RedisProvider, Settings
from oxii.core.logging import get_logger

_RATE_LIMIT_SCRIPT = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return current
"""

_RELEASE_LOCK_SCRIPT = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


class RedisBackend(Protocol):
    async def get(self, key: str) -> Any: ...
    async def set(
        self, key: str, value: str, *, ex: int | None = None, nx: bool | None = None
    ) -> Any: ...
    async def delete(self, *keys: str) -> Any: ...
    async def expire(self, key: str, seconds: int) -> Any: ...
    async def eval(self, script: str, keys: list[str], args: list[str]) -> Any: ...
    async def ping(self) -> Any: ...
    async def close(self) -> None: ...


class LocalRedisBackend:
    def __init__(self, url: str) -> None:
        self._client = redis_asyncio.Redis.from_url(
            url,
            decode_responses=True,
            socket_timeout=3,
            socket_connect_timeout=3,
        )

    async def get(self, key: str) -> Any:
        return await self._client.get(key)

    async def set(
        self, key: str, value: str, *, ex: int | None = None, nx: bool | None = None
    ) -> Any:
        return await self._client.set(key, value, ex=ex, nx=nx)

    async def delete(self, *keys: str) -> Any:
        return await self._client.delete(*keys)

    async def expire(self, key: str, seconds: int) -> Any:
        return await self._client.expire(key, seconds)

    async def eval(self, script: str, keys: list[str], args: list[str]) -> Any:
        return await self._client.eval(script, len(keys), *keys, *args)

    async def ping(self) -> Any:
        return await self._client.ping()

    async def close(self) -> None:
        await self._client.aclose()


class UpstashRedisBackend:
    def __init__(self, url: str, token: str) -> None:
        self._client = UpstashAsyncRedis(url=url, token=token)

    async def get(self, key: str) -> Any:
        return await self._client.get(key)

    async def set(
        self, key: str, value: str, *, ex: int | None = None, nx: bool | None = None
    ) -> Any:
        return await self._client.set(key, value, ex=ex, nx=nx)

    async def delete(self, *keys: str) -> Any:
        return await self._client.delete(*keys)

    async def expire(self, key: str, seconds: int) -> Any:
        return await self._client.expire(key, seconds)

    async def eval(self, script: str, keys: list[str], args: list[str]) -> Any:
        return await self._client.eval(script, keys=keys, args=args)

    async def ping(self) -> Any:
        return await self._client.ping()

    async def close(self) -> None:
        close = getattr(self._client, "close", None)
        if close is not None:
            result = close()
            if hasattr(result, "__await__"):
                await result


class RedisKeys:
    def __init__(self, environment: str) -> None:
        self._env = environment

    def _prefix(self, tenant_id: uuid.UUID | str) -> str:
        return f"oxii:{self._env}:tenant:{tenant_id}"

    def job(self, tenant_id: uuid.UUID | str, job_id: uuid.UUID | str) -> str:
        return f"{self._prefix(tenant_id)}:job:{job_id}"

    def cache(self, tenant_id: uuid.UUID | str, key: str) -> str:
        return f"{self._prefix(tenant_id)}:cache:{key}"

    def rate(self, tenant_id: uuid.UUID | str, user_id: uuid.UUID | str) -> str:
        return f"{self._prefix(tenant_id)}:rate:{user_id}"

    def lock(self, tenant_id: uuid.UUID | str, job_id: uuid.UUID | str) -> str:
        return f"{self._prefix(tenant_id)}:lock:{job_id}"

    def agent(self, tenant_id: uuid.UUID | str, run_id: uuid.UUID | str) -> str:
        return f"{self._prefix(tenant_id)}:agent:{run_id}"

    def idempotency(self, tenant_id: uuid.UUID | str, key: str) -> str:
        return f"{self._prefix(tenant_id)}:idempotency:{key}"


def _is_ok(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    if isinstance(value, str):
        return value.upper() in {"OK", "PONG", "TRUE", "1"}
    return bool(value)


def _to_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return str(value)


def encode_json(value: Any) -> str:
    return orjson.dumps(value).decode("utf-8")


def decode_json(value: Any) -> Any:
    if isinstance(value, bytes):
        return orjson.loads(value)
    if isinstance(value, str):
        return orjson.loads(value)
    return None


class RedisService:
    def __init__(
        self,
        *,
        backend: RedisBackend,
        keys: RedisKeys,
        logger: Any | None = None,
    ) -> None:
        self._backend = backend
        self.keys = keys
        self._logger = logger or get_logger("oxii.redis")

    @property
    def backend(self) -> RedisBackend:
        return self._backend

    async def close(self) -> None:
        await self._backend.close()

    async def health(self) -> bool:
        try:
            result = await self._backend.ping()
            return _is_ok(result) or result is True
        except Exception as exc:
            self._logger.warning("redis_health_failed", error_type=type(exc).__name__)
            return False

    async def get(self, key: str) -> str | None:
        try:
            return _to_text(await self._backend.get(key))
        except Exception as exc:
            self._logger.warning("redis_get_failed", error_type=type(exc).__name__)
            return None

    async def set(self, key: str, value: str, *, ttl_seconds: int) -> bool:
        if ttl_seconds <= 0:
            raise ValueError("Redis writes require a positive TTL")
        try:
            return _is_ok(await self._backend.set(key, value, ex=ttl_seconds))
        except Exception as exc:
            self._logger.warning("redis_set_failed", error_type=type(exc).__name__)
            return False

    async def delete(self, key: str) -> bool:
        try:
            result = await self._backend.delete(key)
            return bool(result)
        except Exception as exc:
            self._logger.warning("redis_delete_failed", error_type=type(exc).__name__)
            return False

    async def expire(self, key: str, *, ttl_seconds: int) -> bool:
        if ttl_seconds <= 0:
            raise ValueError("Redis expire requires a positive TTL")
        try:
            return bool(await self._backend.expire(key, ttl_seconds))
        except Exception as exc:
            self._logger.warning("redis_expire_failed", error_type=type(exc).__name__)
            return False

    async def set_if_not_exists(self, key: str, value: str, *, ttl_seconds: int) -> bool:
        if ttl_seconds <= 0:
            raise ValueError("Redis writes require a positive TTL")
        try:
            return _is_ok(await self._backend.set(key, value, ex=ttl_seconds, nx=True))
        except Exception as exc:
            self._logger.warning("redis_setnx_failed", error_type=type(exc).__name__)
            return False

    async def increment(self, key: str, *, ttl_seconds: int) -> int | None:
        if ttl_seconds <= 0:
            raise ValueError("Redis increments require a positive TTL")
        try:
            result = await self._backend.eval(
                _RATE_LIMIT_SCRIPT, [key], [str(ttl_seconds)]
            )
            return int(result)
        except Exception as exc:
            self._logger.warning("redis_increment_failed", error_type=type(exc).__name__)
            return None

    async def set_json(self, key: str, value: Any, *, ttl_seconds: int) -> bool:
        return await self.set(key, encode_json(value), ttl_seconds=ttl_seconds)

    async def get_json(self, key: str) -> Any | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return decode_json(raw)
        except Exception as exc:
            self._logger.warning("redis_json_decode_failed", error_type=type(exc).__name__)
            return None

    async def acquire_lock(self, key: str, *, token: str, ttl_seconds: int) -> bool:
        return await self.set_if_not_exists(key, token, ttl_seconds=ttl_seconds)

    async def release_lock(self, key: str, *, token: str) -> bool:
        try:
            result = await self._backend.eval(
                _RELEASE_LOCK_SCRIPT, [key], [token]
            )
            return bool(int(result))
        except Exception as exc:
            self._logger.warning("redis_release_lock_failed", error_type=type(exc).__name__)
            return False


def create_redis_service(settings: Settings) -> RedisService:
    keys = RedisKeys(settings.app_env.value)
    if settings.redis_provider is RedisProvider.UPSTASH:
        backend: RedisBackend = UpstashRedisBackend(
            settings.upstash_redis_rest_url,
            settings.upstash_redis_rest_token.get_secret_value(),
        )
    else:
        backend = LocalRedisBackend(settings.redis_url)
    return RedisService(backend=backend, keys=keys)
