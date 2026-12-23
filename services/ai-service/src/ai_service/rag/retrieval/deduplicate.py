from typing import Any


def deduplicate_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop chunks whose text repeats an earlier chunk's, keeping the order.

    RRF already merges a chunk that both searches found (same id). This drops
    different chunks with the same text, such as a paragraph that appears in
    two documents, so copies don't fill the top results. Case and whitespace
    are ignored when comparing.
    """

    seen: set[str] = set()
    unique_chunks: list[dict[str, Any]] = []

    for chunk in chunks:
        text = " ".join(chunk["content"].lower().split())

        if text not in seen:
            seen.add(text)
            unique_chunks.append(chunk)

    return unique_chunks
