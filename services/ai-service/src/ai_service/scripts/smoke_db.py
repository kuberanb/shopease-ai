"""Check that the pool connects and pgvector works from Python.

Run it from services/ai-service with: uv run python -m ai_service.scripts.smoke_db
"""

import asyncio

from pgvector import Vector

from ai_service.core.db import open_pool


async def main() -> None:
    async with open_pool() as pool, pool.acquire() as conn:
        print(await conn.fetchrow("SELECT current_user, current_database(), version()"))

        print(
            "pgvector:",
            await conn.fetchval(
                "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
            ),
        )

        # A vector goes in as a parameter (a list or a Vector) and comes back as a Vector object.
        print(
            "round trip, cosine distance:",
            await conn.fetchrow(
                "SELECT $1::vector, $2::vector <=> $3::vector",
                [1.0, 2.0, 3.0],
                Vector([1, 2, 3]),
                Vector([1, 2, 4]),
            ),
        )

        rows = await conn.fetch(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY table_name"
        )
        print("tables:", [row["table_name"] for row in rows])


if __name__ == "__main__":
    asyncio.run(main())
