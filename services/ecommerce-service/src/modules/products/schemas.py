from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from src.core.pagination import PageParams
from src.core.schemas import Money, Name, RequestModel, Slug

Sort = Literal["newest", "price_low", "price_high", "name"]
Sku = Annotated[str, StringConstraints(max_length=64, pattern=r"^[A-Za-z0-9._-]+$")]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)]
ALT_TEXT_MAX = 300
AltText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=ALT_TEXT_MAX)]


class ImageOut(BaseModel):
    id: UUID
    url: str
    alt_text: str
    position: int
    width: int
    height: int


class ProductListItem(BaseModel):
    """A product in a list, with its main image only."""

    id: UUID
    name: str
    slug: str
    price: Decimal
    in_stock: bool
    category_name: str
    category_slug: str
    image_url: str | None
    image_alt_text: str | None


class ProductOut(BaseModel):
    """A product page, with all images."""

    id: UUID
    name: str
    slug: str
    description: str
    price: Decimal
    in_stock: bool
    category_name: str
    category_slug: str
    images: list[ImageOut]


class AdminProductListItem(ProductListItem):
    sku: str
    stock: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AdminProductOut(ProductOut):
    category_id: UUID
    sku: str
    stock: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductFilters(PageParams):
    search: str = Field("", max_length=100)
    category: str = Field("", max_length=200, description="The slug of a category")
    min_price: Money | None = None
    max_price: Money | None = None
    in_stock: bool | None = None
    sort: Sort = "newest"


class AdminProductFilters(ProductFilters):
    is_active: bool | None = None


class ProductCreate(RequestModel):
    category_id: UUID
    name: Name
    slug: Slug
    sku: Sku
    description: Description = ""
    price: Money
    stock: int = Field(0, ge=0, le=1_000_000)
    is_active: bool = True


class ProductUpdate(RequestModel):
    """Fields that are left out stay as they are. Stock has its own endpoint."""

    category_id: UUID | None = None
    name: Name | None = None
    slug: Slug | None = None
    sku: Sku | None = None
    description: Description | None = None
    price: Money | None = None
    is_active: bool | None = None


class StockChange(RequestModel):
    """How many to add, or to take away with a minus sign."""

    change: int = Field(ge=-1_000_000, le=1_000_000)


class ImageUpdate(RequestModel):
    alt_text: AltText


class ImageOrder(RequestModel):
    """Every image of the product, in the new order. The first one becomes the main image."""

    image_ids: list[UUID] = Field(max_length=100)
