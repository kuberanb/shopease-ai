

from collections.abc import AsyncIterator
from typing import cast

from fastapi import Request

from ai_service.core.db import Connection, Pool


async def get_db(request: Request) -> AsyncIterator[Connection]:
    """Acquire a database connection for the current request."""

    pool: Pool = request.app.state.pool

    async with pool.acquire() as conn:
        # acquire() gives a PoolConnectionProxy, which forwards every Connection method
        # to the real connection. asyncpg makes those methods at runtime, so type checkers
        # can't see them: cast, so conn.fetch(), conn.transaction() and the rest stay typed.
        yield cast(Connection, conn)
