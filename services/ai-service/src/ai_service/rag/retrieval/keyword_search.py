import asyncpg

from ai_service.repositories import document_chunk_repository


async def keyword_search(
    conn: asyncpg.Connection,
    question: str,
    *,
    limit: int = 20,
) -> list[asyncpg.Record]:
    """Find the chunks that share the most words with the question.

    Catches exact terms that vector search can miss, such as "COD" or an
    order ID like "ORD-12345".
    """

    return await document_chunk_repository.search_keyword_chunks(
        conn,
        question,
        limit=limit,
    )
