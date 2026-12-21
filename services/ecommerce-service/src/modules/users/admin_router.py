from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from src.core.dependencies import Connection, CurrentUser
from src.core.pagination import Page
from src.core.responses import ApiResponse
from src.modules.users import service
from src.modules.users.schemas import AdminUserOut, AdminUserUpdate, UserFilters

router = APIRouter(prefix="/users", tags=["Admin: users"])


@router.get("")
async def list_users(
    filters: Annotated[UserFilters, Query()], conn: Connection
) -> ApiResponse[Page[AdminUserOut]]:
    users = await service.list_users(conn, filters)
    return ApiResponse(message="Users", data=users)


@router.get("/{user_id}")
async def get_user(user_id: UUID, conn: Connection) -> ApiResponse[AdminUserOut]:
    user = await service.get_user(conn, user_id)
    return ApiResponse(message="User", data=user)


@router.patch("/{user_id}")
async def update_user(
    user_id: UUID, body: AdminUserUpdate, admin: CurrentUser, conn: Connection
) -> ApiResponse[AdminUserOut]:
    user = await service.update_user(conn, admin.id, user_id, body)
    return ApiResponse(message="User updated", data=user)
