from typing import Annotated

from fastapi import APIRouter, Query

from src.core.dependencies import Connection
from src.core.pagination import Page
from src.core.responses import ApiResponse
from src.modules.products import service
from src.modules.products.schemas import ProductFilters, ProductListItem, ProductOut

router = APIRouter(prefix="/products", tags=["Catalog"])


@router.get("")
async def list_products(
    filters: Annotated[ProductFilters, Query()], conn: Connection
) -> ApiResponse[Page[ProductListItem]]:
    products = await service.list_products(conn, filters)
    return ApiResponse(message="Products", data=products)


@router.get("/{slug}")
async def get_product(slug: str, conn: Connection) -> ApiResponse[ProductOut]:
    product = await service.get_product(conn, slug)
    return ApiResponse(message="Product", data=product)
