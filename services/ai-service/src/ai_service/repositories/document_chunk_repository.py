import json
import re
from typing import Any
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
    metadata_filter: dict[str, Any] | None = None,
) -> list[asyncpg.Record]:
    """Find the chunks closest in meaning to the query (cosine similarity).

    metadata_filter keeps only chunks whose metadata has every key and value
    given, for example {"doc_type": "shipping"}.
    """

    if not query_embedding:
        raise ValueError("Query embedding cannot be empty.")

    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100.")

    # <=> is cosine distance: 0 = same meaning, 2 = opposite.
    # 1 - distance turns it into a similarity, where higher is better.
    # ORDER BY uses the distance itself (smallest first), the form a
    # vector (HNSW) index can speed up.
    # @> is JSONB containment: true when metadata has every key and value in
    # $3. An empty filter, {}, matches every chunk.
    query = """
        SELECT
            c.id,
            c.document_id,
            c.chunk_index,
            c.content,
            c.metadata,
            d.filename,
            1 - (c.embedding <=> $1) AS similarity
        FROM chunks AS c
        JOIN documents AS d ON d.id = c.document_id
        WHERE d.status = 'completed'
          AND c.embedding IS NOT NULL
          AND c.metadata @> $3::jsonb
        ORDER BY c.embedding <=> $1
        LIMIT $2
    """

    return await conn.fetch(
        query,
        Vector(query_embedding),
        limit,
        json.dumps(metadata_filter or {}),
    )


async def search_keyword_chunks(
    conn: asyncpg.Connection,
    query_text: str,
    *,
    limit: int = 20,
    metadata_filter: dict[str, Any] | None = None,
) -> list[asyncpg.Record]:
    """Find the chunks that share the most words with the query (full-text search).

    metadata_filter works as in search_similar_chunks.
    """

    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100.")

    # "Is COD available?" -> "Is | COD | available". In a tsquery, | means OR,
    # so a chunk needs only one of the words to match. Taking only the words
    # also drops punctuation, which to_tsquery would reject.
    words = re.findall(r"\w+", query_text)

    if not words:
        return []

    # to_tsquery turns the words into search terms the same way content_tsv
    # was built: lowercase, stemmed ("refunds" -> "refund"), stop words such
    # as "is" removed. @@ is true when a chunk contains at least one term.
    # ts_rank scores chunks higher when the terms appear more often.
    query = """
        SELECT
            c.id,
            c.document_id,
            c.chunk_index,
            c.content,
            c.metadata,
            d.filename,
            ts_rank(c.content_tsv, to_tsquery('english', $1)) AS keyword_score
        FROM chunks AS c
        JOIN documents AS d ON d.id = c.document_id
        WHERE d.status = 'completed'
          AND c.content_tsv @@ to_tsquery('english', $1)
          AND c.metadata @> $3::jsonb
        ORDER BY keyword_score DESC
        LIMIT $2
    """

    return await conn.fetch(
        query,
        " | ".join(words),
        limit,
        json.dumps(metadata_filter or {}),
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