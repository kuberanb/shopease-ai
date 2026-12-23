
from typing import Any

import asyncpg

from ai_service.core.config import get_settings
from ai_service.rag.retrieval.deduplicate import deduplicate_chunks
from ai_service.rag.retrieval.keyword_search import keyword_search
from ai_service.rag.retrieval.reranker import rerank_chunks
from ai_service.rag.retrieval.rrf import reciprocal_rank_fusion
from ai_service.rag.retrieval.vector_search import vector_search


async def retrieve_relevant_chunks(
    conn: asyncpg.Connection,
    question: str,
    *,
    candidate_limit: int | None = None,
    limit: int | None = None,
    metadata_filter: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Retrieve relevant document chunks for a user question.

    Vector search and keyword search each take their top `candidate_limit`
    chunks, RRF fuses them, duplicates are dropped, and the reranker keeps the
    best `limit`. Both default to the retrieval settings in .env.

    metadata_filter keeps only chunks whose metadata has every key and value
    given, for example {"doc_type": "shipping"}.
    """

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    settings = get_settings()

    if candidate_limit is None:
        candidate_limit = settings.retrieval_candidate_limit

    if limit is None:
        limit = settings.retrieval_top_k

    if not 1 <= limit <= candidate_limit:
        raise ValueError("limit must be between 1 and candidate_limit.")

    # 1. Vector search: chunks closest in meaning.
    vector_results = await vector_search(
        conn,
        question,
        limit=candidate_limit,
        metadata_filter=metadata_filter,
    )

    # 2. Keyword search: chunks that share words with the question.
    keyword_results = await keyword_search(
        conn,
        question,
        limit=candidate_limit,
        metadata_filter=metadata_filter,
    )

    # 3. Fuse both ranked lists into one with RRF.
    candidates = reciprocal_rank_fusion(
        [vector_results, keyword_results],
        limit=candidate_limit,
    )

    # 4. Drop chunks with the same text as a higher-ranked chunk.
    candidates = deduplicate_chunks(candidates)

    # 5. Rerank the candidates against the question and keep the best ones.
    return await rerank_chunks(
        question,
        candidates,
        top_n=limit,
    )
