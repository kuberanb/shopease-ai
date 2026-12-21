"""Checkout, cancelling and status changes. Each runs as one transaction: all of it or nothing."""

import secrets
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import asyncpg

from src.core.config import get_settings
from src.core.exceptions import ConflictError, NotFoundError
from src.core.pagination import Page, PageParams
from src.modules.addresses import repository as addresses_repository
from src.modules.addresses.schemas import Address
from src.modules.cart import repository as cart_repository
from src.modules.orders import repository
from src.modules.orders.schemas import (
    AdminOrderListItem,
    AdminOrderOut,
    OrderFilters,
    OrderItemOut,
    OrderListItem,
    OrderOut,
    StatusUpdate,
    UnavailableItem,
    UnavailableItems,
)
from src.modules.payments import repository as payments_repository
from src.modules.products import repository as products_repository
from src.modules.users import repository as users_repository

NOT_FOUND = "Order not found"

# What an admin may do next. An order that is not listed here is finished.
NEXT_STATUSES = {
    "pending": ("confirmed", "cancelled"),
    "confirmed": ("shipped", "cancelled"),
    "shipped": ("delivered", "cancelled"),
}
CUSTOMER_CAN_CANCEL = ("pending", "confirmed")

# Without 0, O, 1 and I, so a number is easy to read out on the phone.
ORDER_NUMBER_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


async def place_order(
    conn: asyncpg.Connection, user_id: UUID, address_id: UUID, idempotency_key: UUID
) -> tuple[OrderOut, bool]:
    """Turn the cart into an order. Returns the order, and whether it is new."""
    async with conn.transaction():
        # One user's checkouts run one at a time, so a double click finds the first order.
        await users_repository.lock(conn, user_id)
        order_id = await repository.find_by_key(conn, user_id, idempotency_key)
        is_new = order_id is None
        if order_id is None:
            order_id = await _create_order(conn, user_id, address_id, idempotency_key)
    return await get_order(conn, user_id, order_id), is_new


async def _create_order(
    conn: asyncpg.Connection, user_id: UUID, address_id: UUID, idempotency_key: UUID
) -> UUID:
    address = await addresses_repository.get(conn, user_id, address_id)
    if address is None:
        raise NotFoundError("Address not found")
    quantities = await cart_repository.lock_items(conn, user_id)
    if not quantities:
        raise ConflictError("Your cart is empty")

    # From here on, nobody else can change the price or the stock of these products.
    products = await products_repository.lock_for_order(conn, quantities)
    _check_available(products, quantities)
    items = [_to_item(product, quantities[product["id"]]) for product in products]

    settings = get_settings()
    subtotal = sum((item.line_total for item in items), Decimal("0.00"))
    order_id = await repository.create(
        conn,
        user_id,
        _new_order_number(),
        subtotal,
        settings.shipping_fee,
        settings.currency,
        Address(**address).model_dump(),
        idempotency_key,
    )
    await repository.add_items(conn, order_id, items)
    await payments_repository.create(conn, order_id, subtotal + settings.shipping_fee)
    await repository.add_history(conn, order_id, None, "pending", changed_by=user_id)
    await products_repository.change_stock(
        conn, [(item.product_id, -item.quantity) for item in items]
    )
    # Only what was bought, because another tab may just have added something.
    await cart_repository.remove_items(conn, user_id, list(quantities))
    return order_id


def _check_available(products: list[asyncpg.Record], quantities: dict[UUID, int]) -> None:
    missing = []
    for product in products:
        available = product["stock"] if product["is_active"] else 0
        requested = quantities[product["id"]]
        if available < requested:
            missing.append(
                UnavailableItem(
                    product_id=product["id"],
                    name=product["name"],
                    requested=requested,
                    available=available,
                )
            )
    if missing:
        raise ConflictError(
            "Some products are out of stock or no longer sold", data=UnavailableItems(items=missing)
        )


def _to_item(product: asyncpg.Record, quantity: int) -> OrderItemOut:
    return OrderItemOut(
        product_id=product["id"],
        product_name=product["name"],
        sku=product["sku"],
        unit_price=product["price"],
        quantity=quantity,
        line_total=product["price"] * quantity,
    )


def _new_order_number() -> str:
    code = "".join(secrets.choice(ORDER_NUMBER_LETTERS) for _ in range(8))
    return f"ORD-{datetime.now(UTC):%Y%m%d}-{code}"


async def list_orders(
    conn: asyncpg.Connection, user_id: UUID, page: PageParams
) -> Page[OrderListItem]:
    rows, total = await repository.list_page(conn, user_id, page)
    return Page.of([OrderListItem(**row) for row in rows], total, page)


async def get_order(conn: asyncpg.Connection, user_id: UUID, order_id: UUID) -> OrderOut:
    order = await repository.get(conn, order_id, user_id)
    if order is None:
        raise NotFoundError(NOT_FOUND)
    return OrderOut(**order, **await _get_details(conn, order_id))


async def cancel_order(conn: asyncpg.Connection, user_id: UUID, order_id: UUID) -> OrderOut:
    async with conn.transaction():
        status = await repository.lock(conn, order_id, user_id)
        if status is None:
            raise NotFoundError(NOT_FOUND)
        if status not in CUSTOMER_CAN_CANCEL:
            raise ConflictError(f"This order is already {status} and cannot be cancelled")
        await _change_status(conn, order_id, status, "cancelled", changed_by=user_id)
    return await get_order(conn, user_id, order_id)


async def list_all_orders(
    conn: asyncpg.Connection, filters: OrderFilters
) -> Page[AdminOrderListItem]:
    rows, total = await repository.search(conn, filters)
    return Page.of([AdminOrderListItem(**row) for row in rows], total, filters)


async def get_any_order(conn: asyncpg.Connection, order_id: UUID) -> AdminOrderOut:
    order = await repository.get(conn, order_id, user_id=None)
    if order is None:
        raise NotFoundError(NOT_FOUND)
    return AdminOrderOut(**order, **await _get_details(conn, order_id))


async def update_status(
    conn: asyncpg.Connection, admin_id: UUID, order_id: UUID, body: StatusUpdate
) -> AdminOrderOut:
    async with conn.transaction():
        status = await repository.lock(conn, order_id, user_id=None)
        if status is None:
            raise NotFoundError(NOT_FOUND)
        if body.status not in NEXT_STATUSES.get(status, ()):
            raise ConflictError(f"An order that is {status} cannot become {body.status}")
        await _change_status(conn, order_id, status, body.status, admin_id, body.note)
    return await get_any_order(conn, order_id)


async def _change_status(
    conn: asyncpg.Connection,
    order_id: UUID,
    old: str,
    new: str,
    changed_by: UUID,
    note: str | None = None,
) -> None:
    """Everything that belongs to a status change. The caller has locked the order."""
    if new == "cancelled":
        items = await repository.list_items(conn, order_id)
        await products_repository.change_stock(
            conn, [(item["product_id"], item["quantity"]) for item in items]
        )
        await payments_repository.cancel(conn, order_id)
    elif new == "delivered":
        await payments_repository.mark_paid(conn, order_id)
    await repository.set_status(conn, order_id, new)
    await repository.add_history(conn, order_id, old, new, changed_by, note)


async def _get_details(conn: asyncpg.Connection, order_id: UUID) -> dict[str, Any]:
    """Two queries. One join of both lists would repeat every item for every status change."""
    return {
        "items": [dict(row) for row in await repository.list_items(conn, order_id)],
        "history": [dict(row) for row in await repository.list_history(conn, order_id)],
    }
