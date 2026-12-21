from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, Request
from starlette.datastructures import UploadFile

from src.core.config import get_settings
from src.core.dependencies import Connection, Pool
from src.core.exceptions import InvalidInputError, TooLargeError
from src.core.pagination import Page
from src.core.rate_limit import limit_by_user
from src.core.responses import ApiResponse
from src.modules.products import service
from src.modules.products.schemas import (
    ALT_TEXT_MAX,
    AdminProductFilters,
    AdminProductListItem,
    AdminProductOut,
    ImageOrder,
    ImageOut,
    ImageUpdate,
    ProductCreate,
    ProductUpdate,
    StockChange,
)

router = APIRouter(prefix="/products", tags=["Admin: products"])

# The upload is read by hand, so /docs has to be told about the form.
UPLOAD_FORM: dict[str, Any] = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {
                        "file": {"type": "string", "format": "binary"},
                        "alt_text": {"type": "string", "maxLength": ALT_TEXT_MAX},
                    },
                }
            }
        },
    }
}


@router.get("")
async def list_products(
    filters: Annotated[AdminProductFilters, Query()], conn: Connection
) -> ApiResponse[Page[AdminProductListItem]]:
    products = await service.list_all_products(conn, filters)
    return ApiResponse(message="Products", data=products)


@router.post("", status_code=201)
async def create_product(body: ProductCreate, conn: Connection) -> ApiResponse[AdminProductOut]:
    product = await service.create_product(conn, body)
    return ApiResponse(message="Product added", data=product)


@router.get("/{product_id}")
async def get_product(product_id: UUID, conn: Connection) -> ApiResponse[AdminProductOut]:
    product = await service.get_any_product(conn, product_id)
    return ApiResponse(message="Product", data=product)


@router.patch("/{product_id}")
async def update_product(
    product_id: UUID, body: ProductUpdate, conn: Connection
) -> ApiResponse[AdminProductOut]:
    product = await service.update_product(conn, product_id, body)
    return ApiResponse(message="Product updated", data=product)


@router.post("/{product_id}/stock")
async def change_stock(
    product_id: UUID, body: StockChange, conn: Connection
) -> ApiResponse[AdminProductOut]:
    product = await service.change_stock(conn, product_id, body.change)
    return ApiResponse(message="Stock updated", data=product)


@router.post(
    "/{product_id}/images",
    status_code=201,
    dependencies=[limit_by_user("image_upload_user")],
    openapi_extra=UPLOAD_FORM,
)
async def add_image(product_id: UUID, request: Request, pool: Pool) -> ApiResponse[ImageOut]:
    raw, alt_text = await _read_upload(request)
    image = await service.add_image(pool, product_id, raw, alt_text)
    return ApiResponse(message="Image added", data=image)


@router.put("/{product_id}/images/order")
async def reorder_images(
    product_id: UUID, body: ImageOrder, conn: Connection
) -> ApiResponse[AdminProductOut]:
    product = await service.reorder_images(conn, product_id, body.image_ids)
    return ApiResponse(message="Images reordered", data=product)


@router.patch("/{product_id}/images/{image_id}")
async def update_image(
    product_id: UUID, image_id: UUID, body: ImageUpdate, conn: Connection
) -> ApiResponse[ImageOut]:
    image = await service.update_image(conn, product_id, image_id, body.alt_text)
    return ApiResponse(message="Image updated", data=image)


@router.delete("/{product_id}/images/{image_id}")
async def delete_image(product_id: UUID, image_id: UUID, conn: Connection) -> ApiResponse[None]:
    await service.delete_image(conn, product_id, image_id)
    return ApiResponse(message="Image deleted")


async def _read_upload(request: Request) -> tuple[bytes, str]:
    """Read the form here. FastAPI would read the whole file before checking the role."""
    max_bytes = get_settings().image_max_bytes
    async with request.form(max_files=1, max_fields=1) as form:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise InvalidInputError("file", "Choose an image to upload")
        raw = await file.read(max_bytes + 1)
        alt_text = str(form.get("alt_text", "")).strip()
    if len(raw) > max_bytes:
        raise TooLargeError(f"The image is larger than {max_bytes // 1024 // 1024} MB")
    if len(alt_text) > ALT_TEXT_MAX:
        raise InvalidInputError("alt_text", f"Use at most {ALT_TEXT_MAX} characters")
    return raw, alt_text
