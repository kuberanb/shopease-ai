"""SQL for addresses. Every query includes the user, so nobody can reach someone else's address."""

from uuid import UUID

import asyncpg

from src.core.pagination import PageParams
from src.modules.addresses.schemas import AddressCreate, AddressUpdate


async def list_page(
    conn: asyncpg.Connection, user_id: UUID, page: PageParams
) -> tuple[list[asyncpg.Record], int]:
    total = await count(conn, user_id)
    rows = await conn.fetch(
        """
        SELECT id, full_name, phone, line1, line2, city, state, postal_code, country,
               is_default, created_at, updated_at
        FROM addresses
        WHERE user_id = $1
        ORDER BY is_default DESC, created_at DESC, id DESC
        LIMIT $2 OFFSET $3
        """,
        user_id,
        page.page_size,
        page.offset,
    )
    return rows, total


async def count(conn: asyncpg.Connection, user_id: UUID) -> int:
    return await conn.fetchval("SELECT count(*) FROM addresses WHERE user_id = $1", user_id)


async def get(conn: asyncpg.Connection, user_id: UUID, address_id: UUID) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT full_name, phone, line1, line2, city, state, postal_code, country
        FROM addresses
        WHERE id = $2 AND user_id = $1
        """,
        user_id,
        address_id,
    )


async def clear_default(conn: asyncpg.Connection, user_id: UUID) -> None:
    await conn.execute(
        "UPDATE addresses SET is_default = false WHERE user_id = $1 AND is_default", user_id
    )


async def create(
    conn: asyncpg.Connection, user_id: UUID, body: AddressCreate, *, is_default: bool
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        INSERT INTO addresses
            (user_id, full_name, phone, line1, line2, city, state, postal_code, country, is_default)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        RETURNING id, full_name, phone, line1, line2, city, state, postal_code, country,
                  is_default, created_at, updated_at
        """,
        user_id,
        body.full_name,
        body.phone,
        body.line1,
        body.line2,
        body.city,
        body.state,
        body.postal_code,
        body.country,
        is_default,
    )


async def update(
    conn: asyncpg.Connection, user_id: UUID, address_id: UUID, body: AddressUpdate
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        UPDATE addresses
        SET full_name = coalesce($3, full_name),
            phone = coalesce($4, phone),
            line1 = coalesce($5, line1),
            line2 = CASE WHEN $6 THEN $7 ELSE line2 END,
            city = coalesce($8, city),
            state = coalesce($9, state),
            postal_code = coalesce($10, postal_code),
            country = coalesce($11, country),
            is_default = coalesce($12, is_default)
        WHERE id = $2 AND user_id = $1
        RETURNING id, full_name, phone, line1, line2, city, state, postal_code, country,
                  is_default, created_at, updated_at
        """,
        user_id,
        address_id,
        body.full_name,
        body.phone,
        body.line1,
        "line2" in body.model_fields_set,
        body.line2,
        body.city,
        body.state,
        body.postal_code,
        body.country,
        body.is_default,
    )


async def delete(conn: asyncpg.Connection, user_id: UUID, address_id: UUID) -> bool:
    deleted = await conn.fetchval(
        "DELETE FROM addresses WHERE id = $2 AND user_id = $1 RETURNING true", user_id, address_id
    )
    return deleted is not None
