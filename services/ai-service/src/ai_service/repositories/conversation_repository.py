from typing import Literal
from uuid import UUID

import asyncpg

# Must match conversations_status_check in migrations/004_create_conversations.sql.
ConversationStatus = Literal["active", "archived"]


async def create_conversation(
    conn: asyncpg.Connection,
    *,
    user_id: UUID,
    title: str | None = None,
) -> asyncpg.Record:
    query = """
        INSERT INTO conversations (
            user_id,
            title,
            status
        )
        VALUES ($1, $2, 'active')
        RETURNING *
    """

    row = await conn.fetchrow(
        query,
        user_id,
        title,
    )

    # fetchrow() is typed Record | None. INSERT ... RETURNING always returns
    # the new row (or raises), so None here would be a bug.
    if row is None:
        raise RuntimeError("INSERT INTO conversations returned no row")

    return row


async def get_conversation(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    user_id: UUID,
) -> asyncpg.Record | None:
    query = """
        SELECT *
        FROM conversations
        WHERE id = $1
          AND user_id = $2
    """

    return await conn.fetchrow(
        query,
        conversation_id,
        user_id,
    )


async def get_or_create_conversation(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
) -> asyncpg.Record | None:
    """Return the user's conversation, creating it on its first question.

    The client picks the id (a new UUID). None means the id belongs to
    another user's conversation.
    """

    # If the id already exists, whoever owns it, nothing is inserted.
    await conn.execute(
        """
        INSERT INTO conversations (id, user_id)
        VALUES ($1, $2)
        ON CONFLICT (id) DO NOTHING
        """,
        conversation_id,
        user_id,
    )

    return await get_conversation(conn, conversation_id, user_id)


async def list_user_conversations(
    conn: asyncpg.Connection,
    user_id: UUID,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[asyncpg.Record]:
    # id breaks ties: rows with the same updated_at would otherwise come back
    # in any order, and a page could repeat or skip one.
    query = """
        SELECT *
        FROM conversations
        WHERE user_id = $1
        ORDER BY updated_at DESC, id DESC
        LIMIT $2 OFFSET $3
    """

    return await conn.fetch(
        query,
        user_id,
        limit,
        offset,
    )


async def update_conversation_title(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    user_id: UUID,
    title: str,
) -> asyncpg.Record | None:
    query = """
        UPDATE conversations
        SET
            title = $3,
            updated_at = NOW()
        WHERE id = $1
          AND user_id = $2
        RETURNING *
    """

    return await conn.fetchrow(
        query,
        conversation_id,
        user_id,
        title,
    )


async def update_conversation_status(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    user_id: UUID,
    status: ConversationStatus,
) -> asyncpg.Record | None:
    query = """
        UPDATE conversations
        SET
            status = $3,
            updated_at = NOW()
        WHERE id = $1
          AND user_id = $2
        RETURNING *
    """

    return await conn.fetchrow(
        query,
        conversation_id,
        user_id,
        status,
    )


async def update_conversation_summary(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
    summary: str,
    summarized_message_count: int,
) -> asyncpg.Record | None:
    query = """
        UPDATE conversations
        SET
            summary = $3,
            summarized_message_count = $4,
            summary_updated_at = NOW()
        WHERE id = $1
          AND user_id = $2
        RETURNING *
    """

    return await conn.fetchrow(
        query,
        conversation_id,
        user_id,
        summary,
        summarized_message_count,
    )


async def delete_conversation(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    user_id: UUID,
) -> bool:
    result = await conn.execute(
        """
        DELETE FROM conversations
        WHERE id = $1
          AND user_id = $2
        """,
        conversation_id,
        user_id,
    )

    return result == "DELETE 1"