from uuid import UUID

import asyncpg

from src.core.exceptions import NotFoundError
from src.core.pagination import Page, PageParams
from src.modules.categories import repository
from src.modules.categories.schemas import (
    AdminCategoryOut,
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
)


async def list_categories(conn: asyncpg.Connection, page: PageParams) -> Page[CategoryOut]:
    rows, total = await repository.list_page(conn, page, only_active=True)
    return Page.of([CategoryOut(**row) for row in rows], total, page)


async def list_all_categories(conn: asyncpg.Connection, page: PageParams) -> Page[AdminCategoryOut]:
    rows, total = await repository.list_page(conn, page, only_active=False)
    return Page.of([AdminCategoryOut(**row) for row in rows], total, page)


async def create_category(conn: asyncpg.Connection, body: CategoryCreate) -> AdminCategoryOut:
    return AdminCategoryOut(**await repository.create(conn, body))


async def update_category(
    conn: asyncpg.Connection, category_id: UUID, body: CategoryUpdate
) -> AdminCategoryOut:
    category = await repository.update(conn, category_id, body)
    if category is None:
        raise NotFoundError("Category not found")
    return AdminCategoryOut(**category)
