from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response

from src.core.dependencies import Connection, CurrentUser
from src.core.pagination import Page, PageParams
from src.core.rate_limit import limit_by_user
from src.core.responses import ApiResponse
from src.modules.orders import service
from src.modules.orders.schemas import OrderCreate, OrderListItem, OrderOut

router = APIRouter(prefix="/orders", tags=["Orders"])

IdempotencyKey = Annotated[
    UUID, Header(description="A new UUID for each checkout. Repeat it when you try again.")
]


@router.post("", status_code=201, dependencies=[limit_by_user("checkout_user")])
async def place_order(
    body: OrderCreate,
    idempotency_key: IdempotencyKey,
    response: Response,
    user: CurrentUser,
    conn: Connection,
) -> ApiResponse[OrderOut]:
    order, is_new = await service.place_order(conn, user.id, body.address_id, idempotency_key)
    if not is_new:
        response.status_code = 200
        return ApiResponse(message="This order was already placed", data=order)
    return ApiResponse(message="Order placed", data=order)


@router.get("")
async def list_orders(
    page: Annotated[PageParams, Query()], user: CurrentUser, conn: Connection
) -> ApiResponse[Page[OrderListItem]]:
    orders = await service.list_orders(conn, user.id, page)
    return ApiResponse(message="Orders", data=orders)


@router.get("/{order_id}")
async def get_order(order_id: UUID, user: CurrentUser, conn: Connection) -> ApiResponse[OrderOut]:
    order = await service.get_order(conn, user.id, order_id)
    return ApiResponse(message="Order", data=order)


@router.post("/{order_id}/cancel")
async def cancel_order(
    order_id: UUID, user: CurrentUser, conn: Connection
) -> ApiResponse[OrderOut]:
    order = await service.cancel_order(conn, user.id, order_id)
    return ApiResponse(message="Order cancelled", data=order)
