from uuid import UUID

from fastapi import APIRouter

from src.core.dependencies import Connection, CurrentUser
from src.core.responses import ApiResponse
from src.modules.cart import service
from src.modules.cart.schemas import CartOut, CartQuantity

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get("")
async def get_cart(user: CurrentUser, conn: Connection) -> ApiResponse[CartOut]:
    cart = await service.get_cart(conn, user.id)
    return ApiResponse(message="Cart", data=cart)


@router.put("/items/{product_id}")
async def set_quantity(
    product_id: UUID, body: CartQuantity, user: CurrentUser, conn: Connection
) -> ApiResponse[CartOut]:
    cart = await service.set_quantity(conn, user.id, product_id, body.quantity)
    return ApiResponse(message="Cart updated", data=cart)


@router.delete("/items/{product_id}")
async def remove_item(product_id: UUID, user: CurrentUser, conn: Connection) -> ApiResponse[None]:
    await service.remove_item(conn, user.id, product_id)
    return ApiResponse(message="Removed from the cart")


@router.delete("")
async def empty_cart(user: CurrentUser, conn: Connection) -> ApiResponse[None]:
    await service.empty_cart(conn, user.id)
    return ApiResponse(message="Cart emptied")
