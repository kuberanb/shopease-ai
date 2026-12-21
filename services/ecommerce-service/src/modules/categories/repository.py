"""SQL for categories."""

from uuid import UUID

import asyncpg

from src.core.pagination import PageParams
from src.modules.categories.schemas import CategoryCreate, CategoryUpdate


async def list_page(
    conn: asyncpg.Connection, page: PageParams, *, only_active: bool
) -> tuple[list[asyncpg.Record], int]:
    total = await conn.fetchval(
        "SELECT count(*) FROM categories WHERE NOT $1::boolean OR is_active", only_active
    )
    rows = await conn.fetch(
        """
        SELECT id, name, slug, is_active, created_at, updated_at
        FROM categories
        WHERE NOT $1::boolean OR is_active
        ORDER BY name, id
        LIMIT $2 OFFSET $3
        """,
        only_active,
        page.page_size,
        page.offset,
    )
    return rows, total


async def create(conn: asyncpg.Connection, body: CategoryCreate) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        INSERT INTO categories (name, slug, is_active)
        VALUES ($1, $2, $3)
        RETURNING id, name, slug, is_active, created_at, updated_at
        """,
        body.name,
        body.slug,
        body.is_active,
    )


async def update(
    conn: asyncpg.Connection, category_id: UUID, body: CategoryUpdate
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        UPDATE categories
        SET name = coalesce($2, name),
            slug = coalesce($3, slug),
            is_active = coalesce($4, is_active)
        WHERE id = $1
        RETURNING id, name, slug, is_active, created_at, updated_at
        """,
        category_id,
        body.name,
        body.slug,
        body.is_active,
    )
