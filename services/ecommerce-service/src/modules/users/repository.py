"""SQL for users."""

from uuid import UUID

import asyncpg

from src.modules.users.schemas import AdminUserUpdate, ProfileUpdate, UserFilters


async def create(
    conn: asyncpg.Connection,
    email: str,
    password_hash: str,
    full_name: str,
    phone: str | None,
    role: str,
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        INSERT INTO users (email, password_hash, full_name, phone, role)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id, email, full_name, phone, role, created_at
        """,
        email,
        password_hash,
        full_name,
        phone,
        role,
    )


async def get(conn: asyncpg.Connection, user_id: UUID) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT id, email, full_name, phone, role, is_active, created_at, updated_at
        FROM users
        WHERE id = $1
        """,
        user_id,
    )


async def get_credentials(conn: asyncpg.Connection, email: str) -> asyncpg.Record | None:
    return await conn.fetchrow("SELECT id, password_hash FROM users WHERE email = $1", email)


async def get_password_hash(conn: asyncpg.Connection, user_id: UUID) -> str:
    return await conn.fetchval("SELECT password_hash FROM users WHERE id = $1", user_id)


async def lock(conn: asyncpg.Connection, user_id: UUID) -> asyncpg.Record:
    """Until this transaction ends, others that lock the same user have to wait."""
    return await conn.fetchrow(
        "SELECT is_active, password_hash FROM users WHERE id = $1 FOR NO KEY UPDATE", user_id
    )


async def set_password_hash(conn: asyncpg.Connection, user_id: UUID, password_hash: str) -> None:
    await conn.execute("UPDATE users SET password_hash = $2 WHERE id = $1", user_id, password_hash)


async def update_profile(
    conn: asyncpg.Connection, user_id: UUID, body: ProfileUpdate
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        UPDATE users
        SET full_name = coalesce($2, full_name),
            phone = CASE WHEN $3 THEN $4 ELSE phone END
        WHERE id = $1
        RETURNING id, email, full_name, phone, role, created_at
        """,
        user_id,
        body.full_name,
        "phone" in body.model_fields_set,
        body.phone,
    )


# Shared by the page and the total, so they always count the same users.
MATCHING_USERS = """
    FROM users
    WHERE ($1::text IS NULL OR email = $1)
      AND ($2::text IS NULL OR role = $2)
      AND ($3::boolean IS NULL OR is_active = $3)
"""


async def search(
    conn: asyncpg.Connection, filters: UserFilters
) -> tuple[list[asyncpg.Record], int]:
    values = (filters.email, filters.role, filters.is_active)
    total = await conn.fetchval(f"SELECT count(*) {MATCHING_USERS}", *values)
    rows = await conn.fetch(
        f"""
        SELECT id, email, full_name, phone, role, is_active, created_at, updated_at
        {MATCHING_USERS}
        ORDER BY created_at DESC, id DESC
        LIMIT $4 OFFSET $5
        """,
        *values,
        filters.page_size,
        filters.offset,
    )
    return rows, total


async def lock_active_admins(conn: asyncpg.Connection) -> list[UUID]:
    rows = await conn.fetch(
        "SELECT id FROM users WHERE role = 'admin' AND is_active ORDER BY id FOR NO KEY UPDATE"
    )
    return [row["id"] for row in rows]


async def update_access(
    conn: asyncpg.Connection, user_id: UUID, body: AdminUserUpdate
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        UPDATE users
        SET role = coalesce($2, role),
            is_active = coalesce($3, is_active)
        WHERE id = $1
        RETURNING id, email, full_name, phone, role, is_active, created_at, updated_at
        """,
        user_id,
        body.role,
        body.is_active,
    )
