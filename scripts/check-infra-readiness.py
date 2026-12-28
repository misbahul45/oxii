import os
import sys

import psycopg
import redis


def main() -> int:
    database_url = os.environ.get("DATABASE_DIRECT_URL", "")
    redis_url = os.environ.get("REDIS_URL", "")
    if not database_url or not redis_url:
        print(
            "Infrastructure readiness requires DATABASE_DIRECT_URL and REDIS_URL.",
            file=sys.stderr,
        )
        return 1

    try:
        with (
            psycopg.connect(database_url, connect_timeout=3) as connection,
            connection.cursor() as cursor,
        ):
            cursor.execute("SELECT 1")
            postgres_ready = cursor.fetchone() == (1,)
    except (psycopg.Error, ValueError):
        postgres_ready = False
    if not postgres_ready:
        print("PostgreSQL query failed.", file=sys.stderr)
        return 1

    try:
        client = redis.Redis.from_url(
            redis_url, socket_connect_timeout=3, socket_timeout=3
        )
        redis_ready = client.ping() is True
    except (redis.RedisError, ValueError):
        redis_ready = False
    if not redis_ready:
        print("Redis PING failed.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
