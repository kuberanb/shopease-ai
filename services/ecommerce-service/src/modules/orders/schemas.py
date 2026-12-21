from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

from src.core.pagination import PageParams
from src.core.schemas import RequestModel
from src.modules.addresses.schemas import Address

OrderStatus = Literal["pending", "confirmed", "shipped", "delivered", "cancelled"]
Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class OrderCreate(RequestModel):
    address_id: UUID


class OrderItemOut(BaseModel):
    product_id: UUID
    product_name: str
    sku: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class StatusChangeOut(BaseModel):
    from_status: OrderStatus | None
    to_status: OrderStatus
    created_at: datetime


class AdminStatusChangeOut(StatusChangeOut):
    """Only admins see who made a change and their note."""

    changed_by: UUID
    note: str | None


class OrderListItem(BaseModel):
    id: UUID
    order_number: str
    status: OrderStatus
    payment_status: Literal["pending", "paid", "cancelled"]
    total: Decimal
    currency: str
    created_at: datetime


class AdminOrderListItem(OrderListItem):
    user_id: UUID


class OrderOut(OrderListItem):
    subtotal: Decimal
    shipping_fee: Decimal
    payment_method: Literal["cod"]
    paid_at: datetime | None
    shipping_address: Address
    items: list[OrderItemOut]
    history: list[StatusChangeOut]


class AdminOrderOut(OrderOut):
    user_id: UUID
    history: list[AdminStatusChangeOut]


class OrderFilters(PageParams):
    """`date_from` is included and `date_to` is not. Both need a time zone, such as a Z."""

    status: OrderStatus | None = None
    order_number: str | None = Field(None, max_length=50)
    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None


class StatusUpdate(RequestModel):
    status: Literal["confirmed", "shipped", "delivered", "cancelled"]
    note: Note | None = None


class UnavailableItem(BaseModel):
    product_id: UUID
    name: str
    requested: int
    available: int


class UnavailableItems(BaseModel):
    """The `data` when checkout is refused, so the customer knows what to change."""

    items: list[UnavailableItem]
