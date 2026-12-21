"""The PostgreSQL connection pool."""

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg

from src.core.config import get_settings
from src.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

# "Try again later": no connection, a timeout, or another request holding a lock for too long.
TEMPORARY_ERRORS = (
    OSError,  # includes TimeoutError
    asyncpg.PostgresConnectionError,
    asyncpg.OperatorInterventionError,
    asyncpg.InsufficientResourcesError,
    asyncpg.LockNotAvailableError,
    asyncpg.DeadlockDetectedError,
)


def create_pool() -> asyncpg.Pool:
    settings = get_settings()
    return asyncpg.create_pool(
        settings.database_url.get_secret_value(),
        min_size=1,
        max_size=settings.database_pool_size,
        # Read and write JSONB columns as Python dicts.
        init=lambda conn: conn.set_type_codec(
            "jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog"
        ),
        command_timeout=30,
        server_settings={
            "lock_timeout": "5s",
            "idle_in_transaction_session_timeout": "30s",
            # Plan every query for its real values, so a filter that is not used costs nothing.
            "plan_cache_mode": "force_custom_plan",
        },
    )


def _is_lost(conn: asyncpg.Connection) -> bool:
    try:
        return conn.is_closed()
    except asyncpg.InterfaceError:  # the pool has already taken it back
        return True


@asynccontextmanager
async def borrow(pool: asyncpg.Pool) -> AsyncIterator[asyncpg.Connection]:
    """Borrow a connection for a short time. An unavailable database becomes a 503."""
    try:
        async with pool.acquire(timeout=5) as conn:
            try:
                yield conn
            except asyncpg.InterfaceError as exc:
                if not _is_lost(conn):
                    raise  # a mistake in our own code, which must stay a crash
                raise ConnectionError("The database connection was lost") from exc
    except asyncpg.IntegrityConstraintViolationError as exc:
        exc.detail = None  # it repeats the refused row, so it must never reach the log
        raise
    except TEMPORARY_ERRORS as exc:
        logger.error("The database is unavailable or busy", exc_info=exc)
        raise ServiceUnavailableError from exc
