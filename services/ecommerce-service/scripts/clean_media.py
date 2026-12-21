"""Delete image files that no product uses. Run it once a day.

Run it with: uv run python -m scripts.clean_media
"""

import asyncio
import logging
from datetime import timedelta

import asyncpg

from src.core import storage
from src.core.config import get_settings
from src.modules.products import repository

logger = logging.getLogger(__name__)

# A newer file may belong to an upload that is still being saved.
MIN_AGE = timedelta(hours=24)


async def clean_media() -> int:
    """Returns how many files were deleted."""
    old_files = storage.list_old_images(MIN_AGE)
    conn = await asyncpg.connect(get_settings().database_url.get_secret_value())
    try:
        used_files = await repository.list_image_files(conn)
    finally:
        await conn.close()
    unused_files = [name for name in old_files if name not in used_files]
    for name in unused_files:
        await storage.delete_image(name)
    return len(unused_files)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("Deleted %s unused image files", asyncio.run(clean_media()))


if __name__ == "__main__":
    main()
