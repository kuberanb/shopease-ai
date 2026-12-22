import json
from uuid import UUID

import asyncpg
from langchain_core.documents import Document
from pgvector import Vector


async def insert_document_chunks(
    conn: asyncpg.Connection,
    document_id: UUID,
    chunks: list[Document],
    embeddings: list[list[float]],
) -> None:
    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    if not chunks:
        return

    query = """
        INSERT INTO chunks (
            document_id,
            chunk_index,
            content,
            embedding,
            metadata
        )
        VALUES ($1, $2, $3, $4, $5::jsonb)
    """

    records = [
        (
            document_id,
            index,
            chunk.page_content,
            Vector(embedding),
            json.dumps(chunk.metadata),
        )
        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings, strict=True)
        )
    ]

    # Replace, not add: the old chunks go and the new ones come in together.
    # Inside a caller's transaction this becomes a savepoint, so the caller can
    # also set the document's status in the same commit.
    async with conn.transaction():
        await conn.execute(
            """
            DELETE FROM chunks
            WHERE document_id = $1
            """,
            document_id,
        )

        await conn.executemany(query, records)


async def get_document_chunks(
    conn: asyncpg.Connection,
    document_id: UUID,
) -> list[asyncpg.Record]:
    query = """
        SELECT *
        FROM chunks
        WHERE document_id = $1
        ORDER BY chunk_index ASC
    """

    return await conn.fetch(query, document_id)


async def search_similar_chunks(
    conn: asyncpg.Connection,
    query_embedding: list[float],
    *,
    limit: int = 5,
) -> list[asyncpg.Record]:
    # <=> is cosine distance (0 = same direction, 2 = opposite), so
    # 1 - distance is the cosine similarity. A chunk without an embedding has no
    # distance at all: skip it instead of returning it with similarity NULL.
    query = """
        SELECT
            id,
            document_id,
            chunk_index,
            content,
            metadata,
            1 - (embedding <=> $1) AS similarity
        FROM chunks
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> $1
        LIMIT $2
    """

    return await conn.fetch(
        query,
        Vector(query_embedding),
        limit,
    )


async def delete_document_chunks(
    conn: asyncpg.Connection,
    document_id: UUID,
) -> int:
    result = await conn.execute(
        """
        DELETE FROM chunks
        WHERE document_id = $1
        """,
        document_id,
    )

    # execute() returns the command tag, such as "DELETE 12".
    return int(result.split()[-1])