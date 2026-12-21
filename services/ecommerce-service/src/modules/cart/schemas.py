from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from src.core.schemas import RequestModel


class CartItemOut(BaseModel):
    product_id: UUID
    name: str
    slug: str
    price: Decimal
    quantity: int
    line_total: Decimal
    available: bool = Field(description="False if checkout would refuse this item")
    image_url: str | None
    image_alt_text: str | None


class CartOut(BaseModel):
    """What the customer would pay right now."""

    items: list[CartItemOut]
    currency: str
    subtotal: Decimal
    shipping_fee: Decimal
    total: Decimal


class CartQuantity(RequestModel):
    quantity: int = Field(ge=1, le=99)
