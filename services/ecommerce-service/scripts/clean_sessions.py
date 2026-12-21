"""Delete logins that ended a while ago, with their refresh tokens. Run it once a day.

Run it with: uv run python -m scripts.clean_sessions
"""

import asyncio
import logging
from datetime import timedelta

import asyncpg

from src.core.config import get_settings
from src.modules.auth import repository

logger = logging.getLogger(__name__)

# Keep them for a month, to be able to look into a stolen login.
MIN_AGE = timedelta(days=30)


async def clean_sessions() -> int:
    """Returns how many sessions were deleted."""
    conn = await asyncpg.connect(get_settings().database_url.get_secret_value())
    try:
        return await repository.delete_old_sessions(conn, MIN_AGE)
    finally:
        await conn.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("Deleted %s old sessions", asyncio.run(clean_sessions()))


if __name__ == "__main__":
    main()
