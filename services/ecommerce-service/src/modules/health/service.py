import asyncpg
from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.core.database import borrow
from src.core.exceptions import ServiceUnavailableError
from src.modules.health.schemas import Readiness, State


async def check_readiness(pool: asyncpg.Pool, redis: Redis) -> Readiness:
    """Without Redis the shop still works, so only a missing database counts as not ready."""
    readiness = Readiness(database=await _check_database(pool), redis=await _check_redis(redis))
    if readiness.database == "down":
        raise ServiceUnavailableError(readiness)
    return readiness


async def _check_database(pool: asyncpg.Pool) -> State:
    try:
        async with borrow(pool) as conn:
            await conn.execute("SELECT 1")
    except ServiceUnavailableError:
        return "down"
    return "up"


async def _check_redis(redis: Redis) -> State:
    try:
        await redis.ping()
    except RedisError:
        return "down"
    return "up"
