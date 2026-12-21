"""The catalog that customers see, and what admins can change about it."""

from uuid import UUID

import asyncpg

from src.core import storage
from src.core.config import get_settings
from src.core.database import borrow
from src.core.exceptions import ConflictError, InvalidInputError, NotFoundError
from src.core.pagination import Page
from src.modules.products import repository
from src.modules.products.images import convert_image
from src.modules.products.schemas import (
    AdminProductFilters,
    AdminProductListItem,
    AdminProductOut,
    ImageOut,
    ProductCreate,
    ProductFilters,
    ProductListItem,
    ProductOut,
    ProductUpdate,
)

PRODUCT_NOT_FOUND = "Product not found"
IMAGE_NOT_FOUND = "Image not found"


async def list_products(conn: asyncpg.Connection, filters: ProductFilters) -> Page[ProductListItem]:
    rows, total = await repository.search(conn, filters, only_active=True)
    items = [ProductListItem(**row, image_url=storage.image_url(row["image_file"])) for row in rows]
    return Page.of(items, total, filters)


async def get_product(conn: asyncpg.Connection, slug: str) -> ProductOut:
    product = await repository.get_active_by_slug(conn, slug)
    if product is None:
        raise NotFoundError(PRODUCT_NOT_FOUND)
    return ProductOut(**product, images=await _get_images(conn, product["id"]))


async def list_all_products(
    conn: asyncpg.Connection, filters: AdminProductFilters
) -> Page[AdminProductListItem]:
    rows, total = await repository.search(conn, filters, only_active=False)
    items = [
        AdminProductListItem(**row, image_url=storage.image_url(row["image_file"])) for row in rows
    ]
    return Page.of(items, total, filters)


async def get_any_product(conn: asyncpg.Connection, product_id: UUID) -> AdminProductOut:
    product = await repository.get(conn, product_id)
    if product is None:
        raise NotFoundError(PRODUCT_NOT_FOUND)
    return AdminProductOut(**product, images=await _get_images(conn, product_id))


async def create_product(conn: asyncpg.Connection, body: ProductCreate) -> AdminProductOut:
    try:
        product_id = await repository.create(conn, body)
    except asyncpg.ForeignKeyViolationError as exc:
        raise InvalidInputError("category_id", "This category does not exist") from exc
    return await get_any_product(conn, product_id)


async def update_product(
    conn: asyncpg.Connection, product_id: UUID, body: ProductUpdate
) -> AdminProductOut:
    try:
        await repository.update(conn, product_id, body)
    except asyncpg.ForeignKeyViolationError as exc:
        raise InvalidInputError("category_id", "This category does not exist") from exc
    return await get_any_product(conn, product_id)


async def change_stock(conn: asyncpg.Connection, product_id: UUID, change: int) -> AdminProductOut:
    """Takes a change, not a new total, so a sale at the same moment is not overwritten."""
    try:
        await repository.change_stock(conn, [(product_id, change)])
    except asyncpg.CheckViolationError as exc:
        raise ConflictError("There is not enough stock to take away") from exc
    return await get_any_product(conn, product_id)


async def add_image(pool: asyncpg.Pool, product_id: UUID, raw: bytes, alt_text: str) -> ImageOut:
    # The slow conversion runs without a connection, so it does not use up the pool.
    image = await convert_image(raw)
    file_name = await storage.save_image(image.content)
    try:
        async with borrow(pool) as conn, conn.transaction():
            # Without this lock, two uploads at once could both see 7 images and both add one.
            if not await repository.lock(conn, product_id):
                raise NotFoundError(PRODUCT_NOT_FOUND)
            existing = await repository.list_images(conn, product_id)
            most = get_settings().images_per_product
            if len(existing) >= most:
                raise ConflictError(f"A product can have at most {most} images")
            position = existing[-1]["position"] + 1 if existing else 1
            row = await repository.add_image(
                conn, product_id, file_name, alt_text, position, image.width, image.height
            )
    except Exception:
        # The database undoes its own changes, but not the file.
        await storage.delete_image(file_name)
        raise
    return _to_image(row)


async def reorder_images(
    conn: asyncpg.Connection, product_id: UUID, image_ids: list[UUID]
) -> AdminProductOut:
    async with conn.transaction():
        if not await repository.lock(conn, product_id):
            raise NotFoundError(PRODUCT_NOT_FOUND)
        existing = await repository.list_images(conn, product_id)
        if sorted(image_ids) != sorted(image["id"] for image in existing):
            raise InvalidInputError("image_ids", "Send every image of this product exactly once")
        await repository.set_image_order(conn, product_id, image_ids)
    return await get_any_product(conn, product_id)


async def update_image(
    conn: asyncpg.Connection, product_id: UUID, image_id: UUID, alt_text: str
) -> ImageOut:
    row = await repository.update_image(conn, product_id, image_id, alt_text)
    if row is None:
        raise NotFoundError(IMAGE_NOT_FOUND)
    return _to_image(row)


async def delete_image(conn: asyncpg.Connection, product_id: UUID, image_id: UUID) -> None:
    """Row first, file second. A row without its file would show a broken image."""
    file_name = await repository.delete_image(conn, product_id, image_id)
    if file_name is None:
        raise NotFoundError(IMAGE_NOT_FOUND)
    await storage.delete_image(file_name)


async def _get_images(conn: asyncpg.Connection, product_id: UUID) -> list[ImageOut]:
    return [_to_image(row) for row in await repository.list_images(conn, product_id)]


def _to_image(row: asyncpg.Record) -> ImageOut:
    return ImageOut(**row, url=storage.image_url(row["file_name"]))
