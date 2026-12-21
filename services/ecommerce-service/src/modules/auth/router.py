from ipaddress import ip_address
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response

from src.core.config import get_settings
from src.core.dependencies import Connection, CurrentUser, Pool, RedisClient
from src.core.exceptions import ForbiddenError
from src.core.rate_limit import limit_by_ip
from src.core.responses import ApiResponse
from src.modules.auth import service
from src.modules.auth.schemas import AccessToken, LoginRequest, RegisterRequest
from src.modules.auth.service import Tokens
from src.modules.users.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["Auth"])

COOKIE_NAME = "refresh_token"
COOKIE_PATH = "/api/v1/auth"

RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


async def check_origin(request: Request) -> None:
    """The browser adds the cookie by itself, so refuse a request that another website started."""
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    # Apps outside a browser send no Origin header.
    if origin is not None and origin not in (*get_settings().cors_origins, own_origin):
        raise ForbiddenError("This website is not allowed to do this")


@router.post(
    "/register", status_code=201, dependencies=[limit_by_ip("register_ip", fail_open=False)]
)
async def register(body: RegisterRequest, pool: Pool) -> ApiResponse[UserOut]:
    user = await service.register(pool, body)
    return ApiResponse(message="Account created. Please log in.", data=user)


@router.post("/login", dependencies=[limit_by_ip("login_ip", fail_open=False)])
async def login(
    body: LoginRequest, request: Request, response: Response, pool: Pool, redis: RedisClient
) -> ApiResponse[AccessToken]:
    user_agent = request.headers.get("user-agent", "")[:300] or None
    tokens = await service.login(pool, redis, body, user_agent, _client_ip(request))
    return _send_tokens(response, tokens, "Login successful")


@router.post("/refresh", dependencies=[limit_by_ip("refresh_ip"), Depends(check_origin)])
async def refresh(
    response: Response, conn: Connection, refresh_token: RefreshCookie = None
) -> ApiResponse[AccessToken]:
    tokens = await service.refresh(conn, refresh_token)
    return _send_tokens(response, tokens, "Login refreshed")


@router.post("/logout", dependencies=[Depends(check_origin)])
async def logout(
    response: Response, conn: Connection, refresh_token: RefreshCookie = None
) -> ApiResponse[None]:
    await service.logout(conn, refresh_token)
    _delete_cookie(response)
    return ApiResponse(message="Logged out")


@router.post("/logout-all")
async def logout_all(response: Response, user: CurrentUser, conn: Connection) -> ApiResponse[None]:
    await service.logout_all(conn, user.id)
    _delete_cookie(response)
    return ApiResponse(message="Logged out on all devices")


def _client_ip(request: Request) -> str | None:
    try:
        return str(ip_address(request.client.host)) if request.client else None
    except ValueError:  # not an IP address, for example behind a unix socket
        return None


def _send_tokens(response: Response, tokens: Tokens, message: str) -> ApiResponse[AccessToken]:
    settings = get_settings()
    response.set_cookie(
        COOKIE_NAME,
        tokens.refresh_token,
        expires=tokens.refresh_expires_at,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )
    data = AccessToken(
        access_token=tokens.access_token, expires_in=settings.access_token_minutes * 60
    )
    return ApiResponse(message=message, data=data)


def _delete_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME,
        path=COOKIE_PATH,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="strict",
    )
