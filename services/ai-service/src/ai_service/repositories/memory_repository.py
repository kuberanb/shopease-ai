from datetime import datetime
from uuid import UUID

import asyncpg


async def create_memory(
    conn: asyncpg.Connection,
    *,
    user_id: UUID,
    content: str,
    memory_type: str,
    importance: int = 3,  # SMALLINT 1 (low) to 5 (high); see migrations/007_create_memories.sql
    source_message_id: UUID | None = None,
    expires_at: datetime | None = None,  # timezone-aware, e.g. datetime.now(UTC) + timedelta(days=90)
) -> asyncpg.Record:
    query = """
        INSERT INTO memories (
            user_id,
            content,
            memory_type,
            importance,
            source_message_id,
            is_active,
            expires_at
        )
        VALUES ($1, $2, $3, $4, $5, TRUE, $6)
        RETURNING *
    """

    row = await conn.fetchrow(
        query,
        user_id,
        content,
        memory_type,
        importance,
        source_message_id,
        expires_at,
    )

    # fetchrow() is typed Record | None. INSERT ... RETURNING always returns
    # the new row (or raises), so None here would be a bug.
    if row is None:
        raise RuntimeError("INSERT INTO memories returned no row")

    return row


async def get_user_memories(
    conn: asyncpg.Connection,
    user_id: UUID,
    *,
    limit: int = 20,
) -> list[asyncpg.Record]:
    query = """
        SELECT *
        FROM memories
        WHERE user_id = $1
          AND is_active = TRUE
          AND (
              expires_at IS NULL
              OR expires_at > NOW()
          )
        ORDER BY importance DESC, created_at DESC
        LIMIT $2
    """

    return await conn.fetch(
        query,
        user_id,
        limit,
    )


async def get_memory(
    conn: asyncpg.Connection,
    memory_id: UUID,
    user_id: UUID,
) -> asyncpg.Record | None:
    query = """
        SELECT *
        FROM memories
        WHERE id = $1
          AND user_id = $2
    """

    return await conn.fetchrow(
        query,
        memory_id,
        user_id,
    )


async def deactivate_memory(
    conn: asyncpg.Connection,
    memory_id: UUID,
    user_id: UUID,
) -> asyncpg.Record | None:
    query = """
        UPDATE memories
        SET
            is_active = FALSE,
            updated_at = NOW()
        WHERE id = $1
          AND user_id = $2
        RETURNING *
    """

    return await conn.fetchrow(
        query,
        memory_id,
        user_id,
    )


async def delete_expired_memories(
    conn: asyncpg.Connection,
) -> int:
    result = await conn.execute(
        """
        DELETE FROM memories
        WHERE expires_at IS NOT NULL
          AND expires_at <= NOW()
        """
    )

    return int(result.split()[-1])