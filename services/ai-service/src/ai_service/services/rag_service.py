from typing import Any

import asyncpg

from ai_service.services.answer_service import generate_answer
from ai_service.services.retrieval_service import retrieve_relevant_chunks


async def answer_question(
    conn: asyncpg.Connection,
    question: str,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> dict:
    """Retrieve relevant context and generate a grounded answer."""

    # 1. Retrieve relevant document chunks (top-K comes from settings).
    chunks = await retrieve_relevant_chunks(
        conn,
        question,
        metadata_filter=metadata_filter,
    )

    # 2. Handle cases where no relevant chunks are available.
    if not chunks:
        return {
            "answer": "I don't have enough information to answer that question.",
            "sources": [],
        }

    # 3. Build context from retrieved chunks.
    context_parts = []

    for index, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"""
Source {index}
Document: {chunk["filename"]}
Content:
{chunk["content"]}
"""
        )

    context = "\n\n".join(context_parts)

    # 4. Generate the answer.
    answer = await generate_answer(
        question=question,
        context=context,
    )

    # 5. Prepare source references.
    sources = [
        {
            "chunk_id": str(chunk["id"]),
            "document_id": str(chunk["document_id"]),
            "filename": chunk["filename"],
            "rrf_score": chunk["rrf_score"],
            "content": chunk["content"],
        }
        for chunk in chunks
    ]

    return {
        "answer": answer,
        "sources": sources,
    }