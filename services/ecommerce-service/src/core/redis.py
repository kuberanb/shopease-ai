"""The Redis connection, used for rate limits."""

from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from src.core.config import get_settings


def create_redis() -> Redis:
    """Fail fast. While Redis is down, requests must not wait for several attempts."""
    return Redis.from_url(
        get_settings().redis_url.get_secret_value(),
        socket_connect_timeout=1,
        socket_timeout=1,
        retry=Retry(NoBackoff(), 0),
    )
