
import asyncpg

from ai_service.rag.embeddings.embeddings import get_embedding_model
from ai_service.repositories import document_chunk_repository


async def retrieve_relevant_chunks(
    conn: asyncpg.Connection,
    question: str,
    *,
    limit: int = 5,
) -> list[asyncpg.Record]:
    """Retrieve relevant document chunks for a user question."""

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    embedding_model = get_embedding_model()

    # Convert the user's question into a vector.
    query_embedding = await embedding_model.aembed_query(question)

    # Search PostgreSQL for the closest matching chunks.
    chunks = await document_chunk_repository.search_similar_chunks(
        conn,
        query_embedding,
        limit=limit,
    )

    return chunks