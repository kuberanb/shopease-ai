"""Profiles, password changes, and what admins can change about users."""

from uuid import UUID

import asyncpg

from src.core.database import borrow
from src.core.dependencies import LoggedInUser
from src.core.exceptions import ConflictError, ForbiddenError, InvalidInputError, NotFoundError
from src.core.pagination import Page
from src.core.security import hash_password, is_common_password, verify_password
from src.modules.auth import repository as auth_repository
from src.modules.users import repository
from src.modules.users.schemas import (
    AdminUserOut,
    AdminUserUpdate,
    PasswordChange,
    ProfileUpdate,
    UserFilters,
    UserOut,
)


async def get_profile(conn: asyncpg.Connection, user_id: UUID) -> UserOut:
    return UserOut(**await repository.get(conn, user_id))


async def update_profile(conn: asyncpg.Connection, user_id: UUID, body: ProfileUpdate) -> UserOut:
    return UserOut(**await repository.update_profile(conn, user_id, body))


async def change_password(pool: asyncpg.Pool, user: LoggedInUser, body: PasswordChange) -> None:
    if user.role != "admin":
        if len(body.new_password) < 12:
            raise InvalidInputError("new_password", "The password needs at least 12 characters")
        if is_common_password(body.new_password):
            raise InvalidInputError("new_password", "This password is too common")
    async with borrow(pool) as conn:
        old_hash = await repository.get_password_hash(conn, user.id)
    valid, _ = await verify_password(body.current_password, old_hash)
    if not valid:
        raise InvalidInputError("current_password", "This is not your current password")
    new_hash = await hash_password(body.new_password)

    async with borrow(pool) as conn, conn.transaction():
        current = await repository.lock(conn, user.id)
        if current["password_hash"] != old_hash:
            raise ConflictError("Your password was changed at the same time. Please try again.")
        await repository.set_password_hash(conn, user.id, new_hash)
        await auth_repository.end_all_sessions(conn, user.id, keep=user.session_id)


async def list_users(conn: asyncpg.Connection, filters: UserFilters) -> Page[AdminUserOut]:
    rows, total = await repository.search(conn, filters)
    return Page.of([AdminUserOut(**row) for row in rows], total, filters)


async def get_user(conn: asyncpg.Connection, user_id: UUID) -> AdminUserOut:
    user = await repository.get(conn, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return AdminUserOut(**user)


async def update_user(
    conn: asyncpg.Connection, admin_id: UUID, user_id: UUID, body: AdminUserUpdate
) -> AdminUserOut:
    if user_id == admin_id and (body.role == "user" or body.is_active is False):
        raise ConflictError("You cannot demote or deactivate yourself")

    async with conn.transaction():
        # Two admins demoting each other run one after the other, so one admin always stays.
        if admin_id not in await repository.lock_active_admins(conn):
            raise ForbiddenError("Only an admin can do this")
        user = await repository.update_access(conn, user_id, body)
        if user is None:
            raise NotFoundError("User not found")
        if not user["is_active"]:
            await auth_repository.end_all_sessions(conn, user_id)
    return AdminUserOut(**user)
