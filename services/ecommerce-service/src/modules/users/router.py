from fastapi import APIRouter

from src.core.dependencies import Connection, CurrentUser, Pool
from src.core.rate_limit import limit_by_user
from src.core.responses import ApiResponse
from src.modules.users import service
from src.modules.users.schemas import PasswordChange, ProfileUpdate, UserOut

router = APIRouter(prefix="/users/me", tags=["Profile"])


@router.get("")
async def get_profile(user: CurrentUser, conn: Connection) -> ApiResponse[UserOut]:
    profile = await service.get_profile(conn, user.id)
    return ApiResponse(message="Profile", data=profile)


@router.patch("")
async def update_profile(
    body: ProfileUpdate, user: CurrentUser, conn: Connection
) -> ApiResponse[UserOut]:
    profile = await service.update_profile(conn, user.id, body)
    return ApiResponse(message="Profile updated", data=profile)


@router.post("/password", dependencies=[limit_by_user("change_password_user", fail_open=False)])
async def change_password(body: PasswordChange, user: CurrentUser, pool: Pool) -> ApiResponse[None]:
    await service.change_password(pool, user, body)
    return ApiResponse(message="Password changed. Your other devices were logged out.")
