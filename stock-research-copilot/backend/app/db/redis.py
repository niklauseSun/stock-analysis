from functools import lru_cache

from redis import Redis

from app.core.config import get_settings


@lru_cache
def get_redis_client() -> Redis:
    """Create a Redis client from REDIS_URL.

    The client is created lazily and cached for the process. Individual callers
    can use `ping()` or normal Redis commands as needed.
    """

    settings = get_settings()
    return Redis.from_url(
        settings.redis_dsn,
        decode_responses=True,
        socket_connect_timeout=0.2,
        socket_timeout=0.2,
    )
