"""Register, log in, refresh and log out."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

import asyncpg
from redis.asyncio import Redis

from src.core.config import get_settings
from src.core.database import borrow
from src.core.exceptions import ConflictError, UnauthorizedError
from src.core.rate_limit import check_limit
from src.core.security import (
    create_access_token,
    hash_password,
    new_refresh_token,
    sha256,
    verify_password,
)
from src.modules.auth import repository
from src.modules.auth.schemas import LoginRequest, RegisterRequest
from src.modules.users import repository as users_repository
from src.modules.users.schemas import UserOut

logger = logging.getLogger(__name__)

# The same for a wrong email and a wrong password, so nobody can test which emails exist.
WRONG_LOGIN = "Invalid email or password"


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


async def register(pool: asyncpg.Pool, body: RegisterRequest) -> UserOut:
    password_hash = await hash_password(body.password)
    async with borrow(pool) as conn:
        user = await users_repository.create(
            conn, body.email, password_hash, body.full_name, body.phone, role="user"
        )
    return UserOut(**user)


async def login(
    pool: asyncpg.Pool,
    redis: Redis,
    body: LoginRequest,
    user_agent: str | None,
    ip_address: str | None,
) -> Tokens:
    await check_limit(redis, "login_email", sha256(body.email).hex(), fail_open=False)

    async with borrow(pool) as conn:
        user = await users_repository.get_credentials(conn, body.email)
    # The slow check runs without a connection, so it does not use up the pool.
    valid, new_hash = await verify_password(body.password, user["password_hash"] if user else None)
    if not valid:
        raise UnauthorizedError(WRONG_LOGIN)

    async with borrow(pool) as conn, conn.transaction():
        # The user may have been deactivated or changed the password during the check.
        current = await users_repository.lock(conn, user["id"])
        if not current["is_active"] or current["password_hash"] != user["password_hash"]:
            raise UnauthorizedError(WRONG_LOGIN)
        if new_hash:
            await users_repository.set_password_hash(conn, user["id"], new_hash)
        lifetime = timedelta(days=get_settings().session_days)
        session_id = await repository.create_session(
            conn, user["id"], user_agent, ip_address, lifetime
        )
        return await _create_tokens(conn, user["id"], session_id)


async def refresh(conn: asyncpg.Connection, refresh_token: str | None) -> Tokens:
    """Replace the refresh token. Using an old one again may mean that it was stolen."""
    if refresh_token is None:
        raise UnauthorizedError
    retry_time = timedelta(seconds=get_settings().refresh_retry_seconds)

    async with conn.transaction():
        token = await repository.lock_refresh_token(conn, sha256(refresh_token), retry_time)
        if token is None or token["session_over"]:
            raise UnauthorizedError
        if token["used_just_now"]:
            raise ConflictError("This login was just refreshed. Please try again.")
        if token["used"]:
            await repository.end_session(conn, token["session_id"])
        elif token["expired"]:
            raise UnauthorizedError
        else:
            await repository.mark_used(conn, token["id"])
            return await _create_tokens(conn, token["user_id"], token["session_id"])

    # Raised after the commit. Inside the block it would undo ending the session.
    logger.warning("An old refresh token was used again, session %s ended", token["session_id"])
    raise UnauthorizedError


async def logout(conn: asyncpg.Connection, refresh_token: str | None) -> None:
    if refresh_token is not None:
        await repository.end_session_of_token(conn, sha256(refresh_token))


async def logout_all(conn: asyncpg.Connection, user_id: UUID) -> None:
    await repository.end_all_sessions(conn, user_id)


async def _create_tokens(conn: asyncpg.Connection, user_id: UUID, session_id: UUID) -> Tokens:
    refresh_token = new_refresh_token()
    lifetime = timedelta(days=get_settings().refresh_token_days)
    expires_at = await repository.add_refresh_token(
        conn, session_id, sha256(refresh_token), lifetime
    )
    return Tokens(create_access_token(user_id, session_id), refresh_token, expires_at)
