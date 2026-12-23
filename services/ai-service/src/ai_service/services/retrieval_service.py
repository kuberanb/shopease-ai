
from typing import Any

import asyncpg

from ai_service.rag.retrieval.keyword_search import keyword_search
from ai_service.rag.retrieval.reranker import rerank_chunks
from ai_service.rag.retrieval.rrf import reciprocal_rank_fusion
from ai_service.rag.retrieval.vector_search import vector_search


async def retrieve_relevant_chunks(
    conn: asyncpg.Connection,
    question: str,
    *,
    candidate_limit: int = 20,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Retrieve relevant document chunks for a user question.

    Vector search and keyword search each take their top `candidate_limit`
    chunks, RRF fuses them, and the reranker keeps the best `limit`.
    """

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    # 1. Vector search: chunks closest in meaning.
    vector_results = await vector_search(conn, question, limit=candidate_limit)

    # 2. Keyword search: chunks that share words with the question.
    keyword_results = await keyword_search(conn, question, limit=candidate_limit)

    # 3. Fuse both ranked lists into one with RRF.
    candidates = reciprocal_rank_fusion(
        [vector_results, keyword_results],
        limit=candidate_limit,
    )

    # 4. Rerank the candidates against the question and keep the best ones.
    return await rerank_chunks(
        question,
        candidates,
        top_n=limit,
    )
