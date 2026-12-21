"""SQL for sessions and refresh tokens."""

from datetime import datetime, timedelta
from uuid import UUID

import asyncpg


async def get_role(conn: asyncpg.Connection, session_id: UUID, user_id: UUID) -> str | None:
    """The user's role, or None if the session is over or the user is not active."""
    return await conn.fetchval(
        """
        SELECT u.role
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.id = $1 AND s.user_id = $2
          AND s.revoked_at IS NULL AND s.expires_at > now()
          AND u.is_active
        """,
        session_id,
        user_id,
    )


async def create_session(
    conn: asyncpg.Connection,
    user_id: UUID,
    user_agent: str | None,
    ip_address: str | None,
    lifetime: timedelta,
) -> UUID:
    return await conn.fetchval(
        """
        INSERT INTO sessions (user_id, user_agent, ip_address, expires_at)
        VALUES ($1, $2, $3, now() + $4::interval)
        RETURNING id
        """,
        user_id,
        user_agent,
        ip_address,
        lifetime,
    )


async def add_refresh_token(
    conn: asyncpg.Connection, session_id: UUID, token_hash: bytes, lifetime: timedelta
) -> datetime:
    """Returns the expiry time. A token never outlives its session."""
    return await conn.fetchval(
        """
        INSERT INTO refresh_tokens (session_id, token_hash, expires_at)
        SELECT id, $2, least(now() + $3::interval, expires_at)
        FROM sessions
        WHERE id = $1
        RETURNING expires_at
        """,
        session_id,
        token_hash,
        lifetime,
    )


async def lock_refresh_token(
    conn: asyncpg.Connection, token_hash: bytes, retry_time: timedelta
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT t.id, t.session_id, s.user_id,
               t.used_at IS NOT NULL AS used,
               t.used_at > now() - $2::interval AS used_just_now,
               t.expires_at <= now() AS expired,
               s.revoked_at IS NOT NULL OR s.expires_at <= now() AS session_over
        FROM refresh_tokens t
        JOIN sessions s ON s.id = t.session_id
        WHERE t.token_hash = $1
        FOR NO KEY UPDATE OF t
        """,
        token_hash,
        retry_time,
    )


async def mark_used(conn: asyncpg.Connection, refresh_token_id: UUID) -> None:
    await conn.execute("UPDATE refresh_tokens SET used_at = now() WHERE id = $1", refresh_token_id)


async def end_session(conn: asyncpg.Connection, session_id: UUID) -> None:
    await conn.execute(
        "UPDATE sessions SET revoked_at = now() WHERE id = $1 AND revoked_at IS NULL", session_id
    )


async def end_session_of_token(conn: asyncpg.Connection, token_hash: bytes) -> None:
    await conn.execute(
        """
        UPDATE sessions s
        SET revoked_at = now()
        FROM refresh_tokens t
        WHERE t.session_id = s.id AND t.token_hash = $1 AND s.revoked_at IS NULL
        """,
        token_hash,
    )


async def end_all_sessions(
    conn: asyncpg.Connection, user_id: UUID, keep: UUID | None = None
) -> None:
    """End every session of a user, except the one to keep."""
    await conn.execute(
        """
        UPDATE sessions
        SET revoked_at = now()
        WHERE user_id = $1 AND revoked_at IS NULL AND ($2::uuid IS NULL OR id <> $2)
        """,
        user_id,
        keep,
    )


async def delete_old_sessions(conn: asyncpg.Connection, ended_for: timedelta) -> int:
    """The refresh tokens are deleted with them. Returns the number of sessions."""
    return await conn.fetchval(
        """
        WITH deleted AS (
            DELETE FROM sessions
            WHERE least(revoked_at, expires_at) < now() - $1::interval
            RETURNING id
        )
        SELECT count(*) FROM deleted
        """,
        ended_for,
    )
