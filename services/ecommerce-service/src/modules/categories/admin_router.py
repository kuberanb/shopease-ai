from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from src.core.dependencies import Connection
from src.core.pagination import Page, PageParams
from src.core.responses import ApiResponse
from src.modules.categories import service
from src.modules.categories.schemas import AdminCategoryOut, CategoryCreate, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["Admin: categories"])


@router.get("")
async def list_categories(
    page: Annotated[PageParams, Query()], conn: Connection
) -> ApiResponse[Page[AdminCategoryOut]]:
    categories = await service.list_all_categories(conn, page)
    return ApiResponse(message="Categories", data=categories)


@router.post("", status_code=201)
async def create_category(body: CategoryCreate, conn: Connection) -> ApiResponse[AdminCategoryOut]:
    category = await service.create_category(conn, body)
    return ApiResponse(message="Category added", data=category)


@router.patch("/{category_id}")
async def update_category(
    category_id: UUID, body: CategoryUpdate, conn: Connection
) -> ApiResponse[AdminCategoryOut]:
    category = await service.update_category(conn, category_id, body)
    return ApiResponse(message="Category updated", data=category)
