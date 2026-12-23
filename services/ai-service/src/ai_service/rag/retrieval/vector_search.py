from typing import Any

import asyncpg

from ai_service.rag.embeddings.embeddings import get_embedding_model
from ai_service.repositories import document_chunk_repository


async def vector_search(
    conn: asyncpg.Connection,
    question: str,
    *,
    limit: int = 20,
    metadata_filter: dict[str, Any] | None = None,
) -> list[asyncpg.Record]:
    """Find the chunks closest in meaning to the question (cosine similarity)."""

    embedding_model = get_embedding_model()

    # Convert the user's question into a vector.
    query_embedding = await embedding_model.aembed_query(question)

    return await document_chunk_repository.search_similar_chunks(
        conn,
        query_embedding,
        limit=limit,
        metadata_filter=metadata_filter,
    )
