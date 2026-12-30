"""Request limits per user, counted in Redis. The numbers are in config.py."""

import logging
import time
from typing import Any, Literal

from fastapi import Depends, HTTPException, Request, status
from redis.asyncio import Redis
from redis.exceptions import RedisError

from ai_service.core.auth import CurrentUser
from ai_service.core.config import get_settings

logger = logging.getLogger(__name__)


def create_redis() -> Redis:
    """Short timeouts, so requests don't hang while Redis is down."""

    return Redis.from_url(
        get_settings().redis_url.get_secret_value(),
        socket_connect_timeout=1,
        socket_timeout=1,
    )


def limit_per_minute(name: Literal["ask", "upload"]) -> Any:
    """Allow a user <name>_limit_per_minute requests. While Redis is down, allow all."""

    async def check(request: Request, user: CurrentUser) -> None:
        redis: Redis = request.app.state.redis
        limit = getattr(get_settings(), f"{name}_limit_per_minute")

        # The minute is part of the key, so every minute starts a new count at 0.
        minute, second = divmod(int(time.time()), 60)
        key = f"rl:{name}:{user.id}:{minute}"

        try:
            count = await redis.incr(key)
            await redis.expire(key, 60)  # only cleans up old counts
        except RedisError as exc:
            logger.warning("Redis is down, so limit %s was not checked: %s", name, exc)
            return

        if count > limit:
            seconds_left = 60 - second
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many requests. Please try again in {seconds_left} seconds.",
                headers={"Retry-After": str(seconds_left)},
            )

    return Depends(check)
