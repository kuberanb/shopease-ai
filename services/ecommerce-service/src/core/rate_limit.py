"""Request limits, counted in Redis. The numbers are in config.py."""

import logging
from typing import Any

from fastapi import Depends, Request
from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.core.config import Limit, get_settings
from src.core.dependencies import CurrentUser, RedisClient
from src.core.exceptions import ServiceUnavailableError, TooManyRequestsError

logger = logging.getLogger(__name__)


async def check_limit(redis: Redis, name: str, who: str, *, fail_open: bool) -> None:
    """Count a request. `fail_open` decides whether it is allowed while Redis is down."""
    limit: Limit = getattr(get_settings().rate_limits, name)
    key = f"rl:{name}:{who}"
    try:
        # One transaction. The first request of a window starts its timer (nx = only if not set).
        async with redis.pipeline() as pipe:
            pipe.incr(key).expire(key, limit.seconds, nx=True).ttl(key)
            count, _, seconds_left = await pipe.execute()
    except RedisError as exc:
        logger.warning("Redis is unavailable, so limit %s was not checked: %s", name, exc)
        if fail_open:
            return
        raise ServiceUnavailableError from exc
    if count > limit.times:
        raise TooManyRequestsError(retry_after=max(seconds_left, 1))


def limit_by_ip(name: str, *, fail_open: bool = True) -> Any:
    async def check(request: Request, redis: RedisClient) -> None:
        who = request.client.host if request.client else "unknown"
        await check_limit(redis, name, who, fail_open=fail_open)

    return Depends(check)


def limit_by_user(name: str, *, fail_open: bool = True) -> Any:
    async def check(user: CurrentUser, redis: RedisClient) -> None:
        await check_limit(redis, name, str(user.id), fail_open=fail_open)

    return Depends(check)
