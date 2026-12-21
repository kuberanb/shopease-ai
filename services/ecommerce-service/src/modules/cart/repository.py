"""SQL for the shopping cart."""

from uuid import UUID

import asyncpg


async def list_items(conn: asyncpg.Connection, user_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT p.id AS product_id, p.name, p.slug, p.price, ci.quantity,
               p.price * ci.quantity AS line_total,
               p.is_active AND c.is_active AND p.stock >= ci.quantity AS available,
               i.file_name AS image_file, i.alt_text AS image_alt_text
        FROM cart_items ci
        JOIN products p ON p.id = ci.product_id
        JOIN categories c ON c.id = p.category_id
        LEFT JOIN LATERAL (
            SELECT file_name, alt_text
            FROM product_images
            WHERE product_id = p.id
            ORDER BY position
            LIMIT 1
        ) i ON true
        WHERE ci.user_id = $1
        ORDER BY ci.created_at, p.id
        """,
        user_id,
    )


async def set_quantity(
    conn: asyncpg.Connection, user_id: UUID, product_id: UUID, quantity: int
) -> bool:
    """Add or update an item. Returns False if the product is not for sale."""
    saved = await conn.fetchval(
        """
        INSERT INTO cart_items (user_id, product_id, quantity)
        SELECT $1, p.id, $3
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = $2 AND p.is_active AND c.is_active
        ON CONFLICT (user_id, product_id) DO UPDATE SET quantity = excluded.quantity
        RETURNING true
        """,
        user_id,
        product_id,
        quantity,
    )
    return saved is not None


async def lock_items(conn: asyncpg.Connection, user_id: UUID) -> dict[UUID, int]:
    """The quantity of each product. The rows are locked, because checkout deletes them."""
    rows = await conn.fetch(
        "SELECT product_id, quantity FROM cart_items WHERE user_id = $1 FOR UPDATE", user_id
    )
    return {row["product_id"]: row["quantity"] for row in rows}


async def remove_items(conn: asyncpg.Connection, user_id: UUID, product_ids: list[UUID]) -> int:
    """Returns how many were removed."""
    rows = await conn.fetch(
        """
        DELETE FROM cart_items
        WHERE user_id = $1 AND product_id = ANY($2::uuid[])
        RETURNING product_id
        """,
        user_id,
        product_ids,
    )
    return len(rows)


async def remove_all(conn: asyncpg.Connection, user_id: UUID) -> None:
    await conn.execute("DELETE FROM cart_items WHERE user_id = $1", user_id)
