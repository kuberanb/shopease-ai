from typing import Annotated

from fastapi import APIRouter, Query

from src.core.dependencies import Connection
from src.core.pagination import Page, PageParams
from src.core.responses import ApiResponse
from src.modules.categories import service
from src.modules.categories.schemas import CategoryOut

router = APIRouter(prefix="/categories", tags=["Catalog"])


@router.get("")
async def list_categories(
    page: Annotated[PageParams, Query()], conn: Connection
) -> ApiResponse[Page[CategoryOut]]:
    categories = await service.list_categories(conn, page)
    return ApiResponse(message="Categories", data=categories)
