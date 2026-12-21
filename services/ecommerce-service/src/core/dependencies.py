"""What an endpoint can ask for: a database connection, Redis, or the logged-in user."""

from collections.abc import AsyncIterator
from typing import Annotated, NamedTuple
from uuid import UUID

import asyncpg
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis

from src.core.database import borrow
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.core.security import read_access_token
from src.modules.auth import repository as auth_repository


class LoggedInUser(NamedTuple):
    id: UUID
    session_id: UUID
    role: str


async def get_pool(request: Request) -> asyncpg.Pool:
    return request.app.state.pool


async def get_redis(request: Request) -> Redis:
    return request.app.state.redis


Pool = Annotated[asyncpg.Pool, Depends(get_pool)]
RedisClient = Annotated[Redis, Depends(get_redis)]


async def get_connection(pool: Pool) -> AsyncIterator[asyncpg.Connection]:
    async with borrow(pool) as conn:
        yield conn


Connection = Annotated[asyncpg.Connection, Depends(get_connection)]

bearer = HTTPBearer(auto_error=False, description="The access token from /auth/login")
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


async def get_current_user(token: BearerToken, pool: Pool) -> LoggedInUser:
    """Check the session on every request, so a logout or a lost role counts immediately."""
    if token is None:
        raise UnauthorizedError("Please log in")
    user_id, session_id = read_access_token(token.credentials)
    async with borrow(pool) as conn:  # given back at once, so slow endpoints do not hold it
        role = await auth_repository.get_role(conn, session_id, user_id)
    if role is None:
        raise UnauthorizedError
    return LoggedInUser(user_id, session_id, role)


CurrentUser = Annotated[LoggedInUser, Depends(get_current_user)]


async def require_admin(user: CurrentUser) -> None:
    if user.role != "admin":
        raise ForbiddenError("Only an admin can do this")
