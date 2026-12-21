"""Apply the SQL files in migrations/ that this database does not have yet.

Run it with: uv run python -m scripts.migrate
"""

import asyncio
import hashlib
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import asyncpg

from src.core.config import get_settings

logger = logging.getLogger(__name__)

MIGRATIONS = Path(__file__).parent.parent / "migrations"
LOCK_ID = 7_467_732  # any fixed number that nothing else uses
NO_TRANSACTION = "-- no transaction"

SETUP = """
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END
$$;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    checksum TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE TRIGGER trg_schema_migrations_updated_at
    BEFORE UPDATE ON schema_migrations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
"""


class MigrationError(Exception):
    pass


@dataclass(frozen=True)
class Migration:
    name: str
    sql: str
    checksum: str


def read_migrations(folder: Path) -> list[Migration]:
    migrations = []
    for path in sorted(folder.glob("*.sql")):
        # read_text() turns Windows line endings into "\n", so the checksum is always the same.
        sql = path.read_text(encoding="utf-8")
        migrations.append(Migration(path.name, sql, hashlib.sha256(sql.encode()).hexdigest()))
    return migrations


async def migrate(database_url: str, migrations: list[Migration]) -> list[str]:
    """Apply the new files in order and return their names."""
    conn = await asyncpg.connect(database_url)
    try:
        # Held until the connection closes, so two runners never work at the same time.
        await conn.execute("SELECT pg_advisory_lock($1)", LOCK_ID)
        await conn.execute(SETUP)
        rows = await conn.fetch("SELECT version, checksum FROM schema_migrations")
        applied = {row["version"]: row["checksum"] for row in rows}

        new_files = []
        for migration in migrations:
            if migration.name not in applied:
                await _apply(conn, migration)
                new_files.append(migration.name)
            elif applied[migration.name] != migration.checksum:
                raise MigrationError(
                    f"{migration.name} was changed after it was applied. Add a new file instead."
                )
        return new_files
    finally:
        await conn.close()


async def _apply(conn: asyncpg.Connection, migration: Migration) -> None:
    if migration.sql.startswith(NO_TRANSACTION):
        await _run(conn, migration)
        return
    async with conn.transaction():
        await _run(conn, migration)


async def _run(conn: asyncpg.Connection, migration: Migration) -> None:
    await conn.execute(migration.sql)
    await conn.execute(
        "INSERT INTO schema_migrations (version, checksum) VALUES ($1, $2)",
        migration.name,
        migration.checksum,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    database_url = get_settings().database_url.get_secret_value()
    try:
        new_files = asyncio.run(migrate(database_url, read_migrations(MIGRATIONS)))
    except MigrationError as exc:
        sys.exit(str(exc))
    logger.info("Applied: %s", ", ".join(new_files) or "nothing new")


if __name__ == "__main__":
    main()
