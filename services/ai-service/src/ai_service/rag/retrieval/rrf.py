from typing import Any

import asyncpg


def reciprocal_rank_fusion(
    result_lists: list[list[asyncpg.Record]],
    *,
    k: int = 60,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Merge ranked lists of chunks into one list with Reciprocal Rank Fusion.

    A chunk scores 1 / (k + rank) for every list it appears in (rank starts
    at 1), so chunks that rank well in several lists come first. Only ranks
    count, not the raw scores, so lists with different score scales (cosine
    similarity, ts_rank_cd) can be merged. Chunks are matched by their "id".
    """

    if k < 1:
        raise ValueError("k must be at least 1.")

    scores: dict[Any, float] = {}
    chunks: dict[Any, dict[str, Any]] = {}

    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):
            chunk_id = chunk["id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (k + rank)
            chunks.setdefault(chunk_id, dict(chunk))

    # sorted() is stable: chunks with equal scores keep the order they were
    # first seen in, so the first list wins ties.
    ranked_ids = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)

    return [
        {**chunks[chunk_id], "rrf_score": scores[chunk_id]}
        for chunk_id in ranked_ids[:limit]
    ]
