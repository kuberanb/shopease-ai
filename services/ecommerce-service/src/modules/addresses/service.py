from uuid import UUID

import asyncpg

from src.core.exceptions import NotFoundError
from src.core.pagination import Page, PageParams
from src.modules.addresses import repository
from src.modules.addresses.schemas import AddressCreate, AddressOut, AddressUpdate
from src.modules.users import repository as users_repository

NOT_FOUND = "Address not found"


async def list_addresses(
    conn: asyncpg.Connection, user_id: UUID, page: PageParams
) -> Page[AddressOut]:
    rows, total = await repository.list_page(conn, user_id, page)
    return Page.of([AddressOut(**row) for row in rows], total, page)


async def create_address(
    conn: asyncpg.Connection, user_id: UUID, body: AddressCreate
) -> AddressOut:
    async with conn.transaction():
        # Locking the user keeps two requests from both setting a default address.
        await users_repository.lock(conn, user_id)
        is_default = body.is_default or await repository.count(conn, user_id) == 0
        if is_default:
            await repository.clear_default(conn, user_id)
        address = await repository.create(conn, user_id, body, is_default=is_default)
    return AddressOut(**address)


async def update_address(
    conn: asyncpg.Connection, user_id: UUID, address_id: UUID, body: AddressUpdate
) -> AddressOut:
    async with conn.transaction():
        await users_repository.lock(conn, user_id)
        if body.is_default:
            await repository.clear_default(conn, user_id)
        address = await repository.update(conn, user_id, address_id, body)
        if address is None:
            raise NotFoundError(NOT_FOUND)
    return AddressOut(**address)


async def delete_address(conn: asyncpg.Connection, user_id: UUID, address_id: UUID) -> None:
    if not await repository.delete(conn, user_id, address_id):
        raise NotFoundError(NOT_FOUND)
