"""SQL for products and their images."""

from collections.abc import Iterable
from uuid import UUID

import asyncpg

from src.modules.products.schemas import (
    AdminProductFilters,
    ProductCreate,
    ProductFilters,
    ProductUpdate,
    Sort,
)

# The only ways to sort. `id` comes last, so a page never repeats or skips a product.
SORTS: dict[Sort, str] = {
    "newest": "p.created_at DESC, p.id DESC",
    "price_low": "p.price, p.id",
    "price_high": "p.price DESC, p.id DESC",
    "name": "p.name, p.id",
}

# Shared by the page and the total, so they always count the same products.
MATCHES = """
    (NOT $1::boolean OR (p.is_active AND c.is_active))
    AND ($2::boolean IS NULL OR p.is_active = $2)
    AND ($3::text = '' OR p.search_vector @@ websearch_to_tsquery('english', $3))
    AND ($4::text = '' OR p.category_id = (SELECT id FROM categories WHERE slug = $4))
    AND ($5::numeric IS NULL OR p.price >= $5)
    AND ($6::numeric IS NULL OR p.price <= $6)
    AND ($7::boolean IS NULL OR (p.stock > 0) = $7)
"""


async def search(
    conn: asyncpg.Connection, filters: ProductFilters, *, only_active: bool
) -> tuple[list[asyncpg.Record], int]:
    values = (
        only_active,
        filters.is_active if isinstance(filters, AdminProductFilters) else None,
        filters.search,
        filters.category,
        filters.min_price,
        filters.max_price,
        filters.in_stock,
    )
    total = await conn.fetchval(
        f"""
        SELECT count(*)
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE {MATCHES}
        """,  # noqa: S608 - MATCHES is a constant
        *values,
    )
    rows = await conn.fetch(
        f"""
        SELECT p.id, p.name, p.slug, p.sku, p.price, p.stock, p.stock > 0 AS in_stock,
               p.is_active, p.created_at, p.updated_at,
               c.name AS category_name, c.slug AS category_slug,
               i.file_name AS image_file, i.alt_text AS image_alt_text
        FROM products p
        JOIN categories c ON c.id = p.category_id
        LEFT JOIN LATERAL (
            SELECT file_name, alt_text
            FROM product_images
            WHERE product_id = p.id
            ORDER BY position
            LIMIT 1
        ) i ON true
        WHERE {MATCHES}
        ORDER BY {SORTS[filters.sort]}
        LIMIT $8 OFFSET $9
        """,  # noqa: S608 - MATCHES and SORTS are constants
        *values,
        filters.page_size,
        filters.offset,
    )
    return rows, total


async def get_active_by_slug(conn: asyncpg.Connection, slug: str) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT p.id, p.name, p.slug, p.description, p.price, p.stock > 0 AS in_stock,
               c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.slug = $1 AND p.is_active AND c.is_active
        """,
        slug,
    )


async def get(conn: asyncpg.Connection, product_id: UUID) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT p.id, p.category_id, p.name, p.slug, p.sku, p.description, p.price, p.stock,
               p.stock > 0 AS in_stock, p.is_active, p.created_at, p.updated_at,
               c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = $1
        """,
        product_id,
    )


async def create(conn: asyncpg.Connection, body: ProductCreate) -> UUID:
    return await conn.fetchval(
        """
        INSERT INTO products (category_id, name, slug, sku, description, price, stock, is_active)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        RETURNING id
        """,
        body.category_id,
        body.name,
        body.slug,
        body.sku,
        body.description,
        body.price,
        body.stock,
        body.is_active,
    )


async def update(conn: asyncpg.Connection, product_id: UUID, body: ProductUpdate) -> None:
    await conn.execute(
        """
        UPDATE products
        SET category_id = coalesce($2, category_id),
            name = coalesce($3, name),
            slug = coalesce($4, slug),
            sku = coalesce($5, sku),
            description = coalesce($6, description),
            price = coalesce($7, price),
            is_active = coalesce($8, is_active)
        WHERE id = $1
        """,
        product_id,
        body.category_id,
        body.name,
        body.slug,
        body.sku,
        body.description,
        body.price,
        body.is_active,
    )


async def change_stock(conn: asyncpg.Connection, changes: Iterable[tuple[UUID, int]]) -> None:
    """Add or take away stock. Rows are always locked in id order, which prevents deadlocks."""
    await conn.executemany("UPDATE products SET stock = stock + $2 WHERE id = $1", sorted(changes))


async def lock(conn: asyncpg.Connection, product_id: UUID) -> bool:
    """Until this transaction ends, others that lock the same product have to wait."""
    found = await conn.fetchval(
        "SELECT true FROM products WHERE id = $1 FOR NO KEY UPDATE", product_id
    )
    return found is not None


async def lock_for_order(
    conn: asyncpg.Connection, product_ids: Iterable[UUID]
) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT p.id, p.name, p.sku, p.price, p.stock, p.is_active AND c.is_active AS is_active
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = ANY($1::uuid[])
        ORDER BY p.id
        FOR NO KEY UPDATE OF p
        """,
        list(product_ids),
    )


async def list_images(conn: asyncpg.Connection, product_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT id, file_name, alt_text, position, width, height
        FROM product_images
        WHERE product_id = $1
        ORDER BY position
        """,
        product_id,
    )


async def add_image(
    conn: asyncpg.Connection,
    product_id: UUID,
    file_name: str,
    alt_text: str,
    position: int,
    width: int,
    height: int,
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        INSERT INTO product_images (product_id, file_name, alt_text, position, width, height)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING id, file_name, alt_text, position, width, height
        """,
        product_id,
        file_name,
        alt_text,
        position,
        width,
        height,
    )


async def set_image_order(
    conn: asyncpg.Connection, product_id: UUID, image_ids: list[UUID]
) -> None:
    await conn.execute(
        """
        UPDATE product_images i
        SET position = new_order.position
        FROM unnest($2::uuid[]) WITH ORDINALITY AS new_order (id, position)
        WHERE i.id = new_order.id AND i.product_id = $1
        """,
        product_id,
        image_ids,
    )


async def update_image(
    conn: asyncpg.Connection, product_id: UUID, image_id: UUID, alt_text: str
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        UPDATE product_images
        SET alt_text = $3
        WHERE id = $2 AND product_id = $1
        RETURNING id, file_name, alt_text, position, width, height
        """,
        product_id,
        image_id,
        alt_text,
    )


async def delete_image(conn: asyncpg.Connection, product_id: UUID, image_id: UUID) -> str | None:
    """Returns the file name, or None if this product has no such image."""
    return await conn.fetchval(
        "DELETE FROM product_images WHERE id = $2 AND product_id = $1 RETURNING file_name",
        product_id,
        image_id,
    )


async def list_image_files(conn: asyncpg.Connection) -> set[str]:
    return {row["file_name"] for row in await conn.fetch("SELECT file_name FROM product_images")}
