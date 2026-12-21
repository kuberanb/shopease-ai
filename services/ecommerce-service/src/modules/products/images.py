"""Check an uploaded photo and convert it to a clean WebP. Nothing here touches the disk."""

import asyncio
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps

from src.core.config import get_settings
from src.core.exceptions import InvalidInputError, UnsupportedImageError

TOO_MANY_PIXELS = "The width and height of this image are too large"

# Converting a photo can use over 100 MB, so only a few may run at the same time.
_convert_slots = asyncio.Semaphore(2)


@dataclass(frozen=True)
class ConvertedImage:
    content: bytes
    width: int
    height: int


async def convert_image(raw: bytes) -> ConvertedImage:
    async with _convert_slots:
        return await asyncio.to_thread(_convert, raw)


def _convert(raw: bytes) -> ConvertedImage:
    settings = get_settings()
    try:
        # The content decides, not the file name. SVG is refused, because it can contain scripts.
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as original:
            # Checked before decoding, because a small file can expand enough to fill the memory.
            if original.width * original.height > settings.image_max_pixels:
                raise InvalidInputError("file", TOO_MANY_PIXELS)
            # Turn the photo the right way up. Saving it again leaves out the GPS location.
            image = ImageOps.exif_transpose(original)
            if image.mode not in ("RGB", "RGBA"):
                image = image.convert("RGBA")
            image.thumbnail((settings.image_max_side, settings.image_max_side))
            output = BytesIO()
            image.save(output, "WEBP", quality=82)
    except Image.DecompressionBombError as exc:
        raise InvalidInputError("file", TOO_MANY_PIXELS) from exc
    except (OSError, SyntaxError, ValueError) as exc:  # what Pillow raises for a damaged file
        raise UnsupportedImageError("Send a JPEG, PNG or WebP image") from exc
    return ConvertedImage(output.getvalue(), image.width, image.height)
