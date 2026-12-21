"""SQL for orders, their items and their status history."""

from decimal import Decimal
from typing import Any
from uuid import UUID

import asyncpg

from src.core.pagination import PageParams
from src.modules.orders.schemas import OrderFilters, OrderItemOut


async def find_by_key(
    conn: asyncpg.Connection, user_id: UUID, idempotency_key: UUID
) -> UUID | None:
    return await conn.fetchval(
        "SELECT id FROM orders WHERE user_id = $1 AND idempotency_key = $2",
        user_id,
        idempotency_key,
    )


async def create(
    conn: asyncpg.Connection,
    user_id: UUID,
    order_number: str,
    subtotal: Decimal,
    shipping_fee: Decimal,
    currency: str,
    shipping_address: dict[str, Any],
    idempotency_key: UUID,
) -> UUID:
    return await conn.fetchval(
        """
        INSERT INTO orders (user_id, order_number, subtotal, shipping_fee, total, currency,
                            shipping_address, idempotency_key)
        VALUES ($1, $2, $3::numeric, $4::numeric, $3::numeric + $4::numeric, $5, $6, $7)
        RETURNING id
        """,
        user_id,
        order_number,
        subtotal,
        shipping_fee,
        currency,
        shipping_address,
        idempotency_key,
    )


async def add_items(conn: asyncpg.Connection, order_id: UUID, items: list[OrderItemOut]) -> None:
    await conn.executemany(
        """
        INSERT INTO order_items
            (order_id, product_id, product_name, sku, unit_price, quantity, line_total)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        """,
        [
            (
                order_id,
                item.product_id,
                item.product_name,
                item.sku,
                item.unit_price,
                item.quantity,
                item.line_total,
            )
            for item in items
        ],
    )


async def lock(conn: asyncpg.Connection, order_id: UUID, user_id: UUID | None) -> str | None:
    """Returns the status. `user_id` is None only when an admin asks, who may open any order."""
    return await conn.fetchval(
        """
        SELECT status
        FROM orders
        WHERE id = $1 AND ($2::uuid IS NULL OR user_id = $2)
        FOR NO KEY UPDATE
        """,
        order_id,
        user_id,
    )


async def set_status(conn: asyncpg.Connection, order_id: UUID, status: str) -> None:
    await conn.execute("UPDATE orders SET status = $2 WHERE id = $1", order_id, status)


async def add_history(
    conn: asyncpg.Connection,
    order_id: UUID,
    from_status: str | None,
    to_status: str,
    changed_by: UUID,
    note: str | None = None,
) -> None:
    await conn.execute(
        """
        INSERT INTO order_status_history (order_id, from_status, to_status, changed_by, note)
        VALUES ($1, $2, $3, $4, $5)
        """,
        order_id,
        from_status,
        to_status,
        changed_by,
        note,
    )


async def get(
    conn: asyncpg.Connection, order_id: UUID, user_id: UUID | None
) -> asyncpg.Record | None:
    """`user_id` is None only when an admin asks, who may open any order."""
    return await conn.fetchrow(
        """
        SELECT o.id, o.user_id, o.order_number, o.status, o.subtotal, o.shipping_fee, o.total,
               o.currency, o.shipping_address, o.created_at,
               p.method AS payment_method, p.status AS payment_status, p.paid_at
        FROM orders o
        JOIN payments p ON p.order_id = o.id
        WHERE o.id = $1 AND ($2::uuid IS NULL OR o.user_id = $2)
        """,
        order_id,
        user_id,
    )


async def list_items(conn: asyncpg.Connection, order_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT product_id, product_name, sku, unit_price, quantity, line_total
        FROM order_items
        WHERE order_id = $1
        ORDER BY product_name, id
        """,
        order_id,
    )


async def list_history(conn: asyncpg.Connection, order_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT from_status, to_status, changed_by, note, created_at
        FROM order_status_history
        WHERE order_id = $1
        ORDER BY created_at, id
        """,
        order_id,
    )


async def list_page(
    conn: asyncpg.Connection, user_id: UUID, page: PageParams
) -> tuple[list[asyncpg.Record], int]:
    total = await conn.fetchval("SELECT count(*) FROM orders WHERE user_id = $1", user_id)
    rows = await conn.fetch(
        """
        SELECT o.id, o.order_number, o.status, o.total, o.currency, o.created_at,
               p.status AS payment_status
        FROM orders o
        JOIN payments p ON p.order_id = o.id
        WHERE o.user_id = $1
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT $2 OFFSET $3
        """,
        user_id,
        page.page_size,
        page.offset,
    )
    return rows, total


# Shared by the page and the total, so they always count the same orders.
MATCHES = """
    ($1::text IS NULL OR o.status = $1)
    AND ($2::text IS NULL OR o.order_number = $2)
    AND ($3::timestamptz IS NULL OR o.created_at >= $3)
    AND ($4::timestamptz IS NULL OR o.created_at < $4)
"""


async def search(
    conn: asyncpg.Connection, filters: OrderFilters
) -> tuple[list[asyncpg.Record], int]:
    values = (filters.status, filters.order_number, filters.date_from, filters.date_to)
    # Every order has exactly one payment, so counting does not need the join.
    total = await conn.fetchval(
        f"SELECT count(*) FROM orders o WHERE {MATCHES}",  # noqa: S608 - MATCHES is a constant
        *values,
    )
    rows = await conn.fetch(
        f"""
        SELECT o.id, o.user_id, o.order_number, o.status, o.total, o.currency, o.created_at,
               p.status AS payment_status
        FROM orders o
        JOIN payments p ON p.order_id = o.id
        WHERE {MATCHES}
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT $5 OFFSET $6
        """,  # noqa: S608 - MATCHES is a constant
        *values,
        filters.page_size,
        filters.offset,
    )
    return rows, total
