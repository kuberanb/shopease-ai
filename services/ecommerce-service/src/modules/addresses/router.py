from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from src.core.dependencies import Connection, CurrentUser
from src.core.pagination import Page, PageParams
from src.core.responses import ApiResponse
from src.modules.addresses import service
from src.modules.addresses.schemas import AddressCreate, AddressOut, AddressUpdate

router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.get("")
async def list_addresses(
    page: Annotated[PageParams, Query()], user: CurrentUser, conn: Connection
) -> ApiResponse[Page[AddressOut]]:
    addresses = await service.list_addresses(conn, user.id, page)
    return ApiResponse(message="Addresses", data=addresses)


@router.post("", status_code=201)
async def create_address(
    body: AddressCreate, user: CurrentUser, conn: Connection
) -> ApiResponse[AddressOut]:
    address = await service.create_address(conn, user.id, body)
    return ApiResponse(message="Address added", data=address)


@router.patch("/{address_id}")
async def update_address(
    address_id: UUID, body: AddressUpdate, user: CurrentUser, conn: Connection
) -> ApiResponse[AddressOut]:
    address = await service.update_address(conn, user.id, address_id, body)
    return ApiResponse(message="Address updated", data=address)


@router.delete("/{address_id}")
async def delete_address(
    address_id: UUID, user: CurrentUser, conn: Connection
) -> ApiResponse[None]:
    await service.delete_address(conn, user.id, address_id)
    return ApiResponse(message="Address deleted")
