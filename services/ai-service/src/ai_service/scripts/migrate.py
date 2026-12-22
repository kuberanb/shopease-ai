
import asyncio
from pathlib import Path

import asyncpg

from ai_service.core.config import get_settings

# services/ai-service/migrations (this file is src/ai_service/scripts/migrate.py)
MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "migrations"


async def migrate() -> None:
    settings = get_settings()

    conn = await asyncpg.connect(
        settings.rag_database_url.get_secret_value()
    )

    try:
        # Create the migration tracking table.
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        # Get SQL files in execution order.
        migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

        for file in migration_files:
            version = file.name

            # Check whether this migration was already applied.
            exists = await conn.fetchval(
                """
                SELECT EXISTS(
                    SELECT 1
                    FROM schema_migrations
                    WHERE version = $1
                )
                """,
                version,
            )

            if exists:
                print(f"Skipping {version}")
                continue

            sql = file.read_text(encoding="utf-8")

            print(f"Applying {version}")

            # Execute SQL and record the migration atomically.
            async with conn.transaction():
                await conn.execute(sql)

                await conn.execute(
                    """
                    INSERT INTO schema_migrations (version)
                    VALUES ($1)
                    """,
                    version,
                )

            print(f"Applied {version}")

        print("All migrations completed.")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(migrate())
