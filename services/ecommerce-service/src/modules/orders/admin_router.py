from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from src.core.dependencies import Connection, CurrentUser
from src.core.pagination import Page
from src.core.responses import ApiResponse
from src.modules.orders import service
from src.modules.orders.schemas import (
    AdminOrderListItem,
    AdminOrderOut,
    OrderFilters,
    StatusUpdate,
)

router = APIRouter(prefix="/orders", tags=["Admin: orders"])


@router.get("")
async def list_orders(
    filters: Annotated[OrderFilters, Query()], conn: Connection
) -> ApiResponse[Page[AdminOrderListItem]]:
    orders = await service.list_all_orders(conn, filters)
    return ApiResponse(message="Orders", data=orders)


@router.get("/{order_id}")
async def get_order(order_id: UUID, conn: Connection) -> ApiResponse[AdminOrderOut]:
    order = await service.get_any_order(conn, order_id)
    return ApiResponse(message="Order", data=order)


@router.patch("/{order_id}/status")
async def update_status(
    order_id: UUID, body: StatusUpdate, admin: CurrentUser, conn: Connection
) -> ApiResponse[AdminOrderOut]:
    order = await service.update_status(conn, admin.id, order_id, body)
    return ApiResponse(message=f"Order {body.status}", data=order)
