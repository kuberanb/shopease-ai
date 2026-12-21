"""Image files on disk. This is the only code that touches the media folder."""

import asyncio
import logging
import mimetypes
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Response
from fastapi.staticfiles import StaticFiles

from src.core.config import get_settings

logger = logging.getLogger(__name__)

# Python 3.12 does not know this type, so images would be sent as plain binary data.
mimetypes.add_type("image/webp", ".webp")


def image_folder() -> Path:
    folder = get_settings().media_root / "products"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def image_url(file_name: str | None) -> str | None:
    if file_name is None:
        return None
    return f"{get_settings().media_base_url.rstrip('/')}/products/{file_name}"


async def save_image(content: bytes) -> str:
    """Save under a new random name. The uploader's file name is never used."""
    file_name = f"{uuid4()}.webp"
    await asyncio.to_thread((image_folder() / file_name).write_bytes, content)
    return file_name


async def delete_image(file_name: str) -> None:
    """Only log a failure, because a leftover file is harmless. clean_media.py removes it later."""
    try:
        await asyncio.to_thread((image_folder() / file_name).unlink, missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete image %s", file_name, exc_info=exc)


def list_old_images(older_than: timedelta) -> list[str]:
    limit = (datetime.now(UTC) - older_than).timestamp()
    return [path.name for path in image_folder().glob("*.webp") if path.stat().st_mtime < limit]


class ImageFiles(StaticFiles):
    """Serves the images. Browsers may keep them, because a file name is never used twice."""

    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
