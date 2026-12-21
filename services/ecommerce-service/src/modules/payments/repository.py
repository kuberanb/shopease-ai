"""SQL for payments. Orders use it. There is one payment per order, paid in cash on delivery."""

from decimal import Decimal
from uuid import UUID

import asyncpg


async def create(conn: asyncpg.Connection, order_id: UUID, amount: Decimal) -> None:
    await conn.execute("INSERT INTO payments (order_id, amount) VALUES ($1, $2)", order_id, amount)


async def mark_paid(conn: asyncpg.Connection, order_id: UUID) -> None:
    await conn.execute(
        "UPDATE payments SET status = 'paid', paid_at = now() WHERE order_id = $1", order_id
    )


async def cancel(conn: asyncpg.Connection, order_id: UUID) -> None:
    await conn.execute("UPDATE payments SET status = 'cancelled' WHERE order_id = $1", order_id)
