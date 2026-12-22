import json
from uuid import UUID

import asyncpg


async def insert_message_sources(
    conn: asyncpg.Connection,
    message_id: UUID,
    sources: list[dict],
) -> None:
    if not sources:
        return

    query = """
        INSERT INTO message_sources (
            message_id,
            chunk_id,
            rank,
            relevance_score,
            metadata
        )
        VALUES ($1, $2, $3, $4, $5::jsonb)
        ON CONFLICT (message_id, chunk_id)
        DO UPDATE SET
            rank = EXCLUDED.rank,
            relevance_score = EXCLUDED.relevance_score,
            metadata = EXCLUDED.metadata
    """

    records = [
        (
            message_id,
            source["chunk_id"],
            source["rank"],
            source.get("relevance_score"),
            json.dumps(source.get("metadata", {})),
        )
        for source in sources
    ]

    async with conn.transaction():
        await conn.executemany(query, records)


async def get_message_sources(
    conn: asyncpg.Connection,
    message_id: UUID,
) -> list[asyncpg.Record]:
    # LEFT JOIN: when a document is deleted, its chunks go and chunk_id becomes
    # NULL (migration 006). The citation must still be shown, from the
    # metadata snapshot, so the chunk and document columns are NULL then.
    query = """
        SELECT
            ms.message_id,
            ms.chunk_id,
            ms.rank,
            ms.relevance_score,
            ms.metadata AS source_metadata,
            c.document_id,
            c.chunk_index,
            c.content,
            d.filename
        FROM message_sources ms
        LEFT JOIN chunks c
            ON c.id = ms.chunk_id
        LEFT JOIN documents d
            ON d.id = c.document_id
        WHERE ms.message_id = $1
        ORDER BY ms.rank ASC
    """

    return await conn.fetch(query, message_id)


async def delete_message_sources(
    conn: asyncpg.Connection,
    message_id: UUID,
) -> None:
    await conn.execute(
        """
        DELETE FROM message_sources
        WHERE message_id = $1
        """,
        message_id,
    )