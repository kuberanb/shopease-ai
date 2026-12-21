from decimal import Decimal
from uuid import UUID

import asyncpg

from src.core.config import get_settings
from src.core.exceptions import NotFoundError
from src.core.storage import image_url
from src.modules.cart import repository
from src.modules.cart.schemas import CartItemOut, CartOut


async def get_cart(conn: asyncpg.Connection, user_id: UUID) -> CartOut:
    rows = await repository.list_items(conn, user_id)
    items = [CartItemOut(**row, image_url=image_url(row["image_file"])) for row in rows]
    settings = get_settings()
    nothing = Decimal("0.00")
    subtotal = sum((item.line_total for item in items), nothing)
    shipping_fee = settings.shipping_fee if items else nothing
    return CartOut(
        items=items,
        currency=settings.currency,
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total=subtotal + shipping_fee,
    )


async def set_quantity(
    conn: asyncpg.Connection, user_id: UUID, product_id: UUID, quantity: int
) -> CartOut:
    if not await repository.set_quantity(conn, user_id, product_id, quantity):
        raise NotFoundError("Product not found")
    return await get_cart(conn, user_id)


async def remove_item(conn: asyncpg.Connection, user_id: UUID, product_id: UUID) -> None:
    if await repository.remove_items(conn, user_id, [product_id]) == 0:
        raise NotFoundError("This product is not in your cart")


async def empty_cart(conn: asyncpg.Connection, user_id: UUID) -> None:
    await repository.remove_all(conn, user_id)
