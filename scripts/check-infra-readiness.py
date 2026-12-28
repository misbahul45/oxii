import os
import sys

import psycopg
import redis


def main() -> int:
    database_url = os.environ.get("DATABASE_DIRECT_URL", "")
    redis_url = os.environ.get("REDIS_URL", "")
    if not database_url or not redis_url:
        print("Infrastructure readiness requires DATABASE_DIRECT_URL and REDIS_URL.", file=sys.stderr)
        return 1

    try:
        with psycopg.connect(database_url, connect_timeout=3) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    raise RuntimeError("PostgreSQL returned an unexpected query result")
    except Exception:
        print("PostgreSQL query failed.", file=sys.stderr)
        return 1

    try:
        client = redis.Redis.from_url(redis_url, socket_connect_timeout=3, socket_timeout=3)
        if client.ping() is not True:
            raise RuntimeError("Redis returned an unexpected PING result")
    except Exception:
        print("Redis PING failed.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
