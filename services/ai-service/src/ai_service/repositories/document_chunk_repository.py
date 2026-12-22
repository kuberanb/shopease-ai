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
    """Find the most relevant chunks using cosine similarity."""

    if not query_embedding:
        raise ValueError("Query embedding cannot be empty.")

    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100.")

    query = """
        SELECT
            dc.id,
            dc.document_id,
            dc.chunk_index,
            dc.content,
            dc.metadata,
            d.filename,
            1 - (dc.embedding <=> $1) AS similarity
        FROM chunks AS dc
        INNER JOIN documents AS d
            ON d.id = dc.document_id
        WHERE d.status = 'completed'
          AND dc.embedding IS NOT NULL
        ORDER BY dc.embedding <=> $1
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