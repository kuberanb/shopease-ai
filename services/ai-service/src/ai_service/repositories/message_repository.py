
import json
from typing import Literal
from uuid import UUID

import asyncpg


MessageRole = Literal["user", "assistant", "tool"]


async def create_message(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
    role: MessageRole,
    content: str | None,
    metadata: dict | None = None,
    model: str | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
) -> asyncpg.Record:
    """Create a message in a customer's conversation."""

    query = """
        INSERT INTO messages (
            conversation_id,
            role,
            content,
            metadata,
            model,
            input_tokens,
            output_tokens
        )
        SELECT $1, $3, $4, $5::jsonb, $6, $7, $8
        FROM conversations
        WHERE id = $1
          AND user_id = $2
          AND status = 'active'
        RETURNING *
    """

    async with conn.transaction():
        row = await conn.fetchrow(
            query,
            conversation_id,
            user_id,
            role,
            content,
            json.dumps(metadata or {}),
            model,
            input_tokens,
            output_tokens,
        )

        if row is None:
            raise LookupError("Active conversation not found.")

        await conn.execute(
            """
            UPDATE conversations
            SET updated_at = NOW()
            WHERE id = $1
              AND user_id = $2
            """,
            conversation_id,
            user_id,
        )

    return row


async def get_recent_messages(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
    limit: int = 10,
) -> list[asyncpg.Record]:
    """Retrieve recent messages in chronological order."""

    query = """
        SELECT *
        FROM (
            SELECT m.*
            FROM messages m
            INNER JOIN conversations c
                ON c.id = m.conversation_id
            WHERE m.conversation_id = $1
              AND c.user_id = $2
            ORDER BY m.created_at DESC, m.id DESC
            LIMIT $3
        ) recent_messages
        ORDER BY created_at ASC, id ASC
    """

    return await conn.fetch(
        query,
        conversation_id,
        user_id,
        limit,
    )


async def get_messages(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
    offset: int = 0,
) -> list[asyncpg.Record]:
    """Retrieve messages in chronological order, skipping the first `offset`."""

    query = """
        SELECT m.*
        FROM messages m
        INNER JOIN conversations c
            ON c.id = m.conversation_id
        WHERE m.conversation_id = $1
          AND c.user_id = $2
        ORDER BY m.created_at ASC, m.id ASC
        OFFSET $3
    """

    return await conn.fetch(
        query,
        conversation_id,
        user_id,
        offset,
    )
