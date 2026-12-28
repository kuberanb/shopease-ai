"""Connection pool for the RAG knowledge base (Postgres with pgvector).

Open one pool when the program starts and share it; don't connect per query.

    async with open_pool() as pool, pool.acquire() as conn:
        count = await conn.fetchval("SELECT count(*) FROM chunks")

Outside `async with conn.transaction():` each statement commits by itself.
"""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg
from pgvector.asyncpg import register_vector

from ai_service.core.config import get_settings

type Connection = asyncpg.Connection
type Pool = asyncpg.Pool


async def _init(conn: Connection) -> None:
    """Run once on every new connection the pool opens."""
    # Teach this connection the vector type: pass a list of floats (or pgvector.Vector)
    # as a query parameter, and vector columns come back as Vector objects.
    # It looks the type up in the database, so run the migrations first.
    await register_vector(conn)
    # JSONB columns come back as Python dicts, not as text. The repositories already
    # pass JSON text (json.dumps), so str only hands it on.
    await conn.set_type_codec(
        "jsonb", encoder=str, decoder=json.loads, schema="pg_catalog"
    )


def create_pool(timeout: float = 10.0) -> Pool:
    """Return a pool that is not connected yet: `await` it, or use open_pool()."""
    settings = get_settings()
    return asyncpg.create_pool(
        settings.rag_database_url.get_secret_value(),
        min_size=settings.rag_database_min_pool_size,
        max_size=settings.rag_database_max_pool_size,
        init=_init,
        timeout=timeout,  # seconds to wait for each new connection
    )


@asynccontextmanager
async def open_pool(timeout: float = 10.0) -> AsyncIterator[Pool]:
    """Open the pool, wait until it can connect, and close it at the end."""
    pool = create_pool(timeout)
    # Opens min_size connections now, so a wrong password or a stopped container
    # fails here instead of on the first query.
    await pool
    try:
        yield pool
    finally:
        await pool.close()
