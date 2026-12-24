
from typing import Any
from uuid import UUID

import asyncpg

from ai_service.graphs.rag.graph import RAGContext
from ai_service.services.conversation_context_service import (
    load_chat_history,
    save_turn,
)

# Old direct implementation — retained for reference.
# from ai_service.services.answer_service import generate_answer
# from ai_service.services.retrieval_service import retrieve_relevant_chunks


async def answer_question(
    graph,
    conn: asyncpg.Connection,
    question: str,
    conversation_id: UUID,
    user_id: UUID,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> dict:
    """Execute the RAG graph and return a grounded answer with sources."""

    # OLD IMPLEMENTATION:
    #
    # 1. Retrieve relevant document chunks.
    #
    # chunks = await retrieve_relevant_chunks(
    #     conn,
    #     question,
    #     metadata_filter=metadata_filter,
    # )
    #
    # 2. Handle cases where no relevant chunks are available.
    #
    # if not chunks:
    #     return {
    #         "answer": "I don't have enough information to answer that question.",
    #         "sources": [],
    #     }
    #
    # 3. Build context from retrieved chunks.
    #
    # context_parts = []
    #
    # for chunk in chunks:
    #     page_number = chunk["metadata"].get("page_number")
    #
    #     source_details = f"Document: {chunk['filename']}"
    #
    #     if page_number is not None:
    #         source_details += f"\nPage: {page_number}"
    #
    #     context_parts.append(
    #         f"""
    #         {source_details}
    #         Content:
    #         {chunk["content"]}
    #         """
    #     )
    #
    # context = "\n\n".join(context_parts)
    #
    # 4. Generate the answer.
    #
    # answer = await generate_answer(
    #     question=question,
    #     context=context,
    # )

    # NEW IMPLEMENTATION:

    # 1. Load the conversation so far: the summary of the older messages,
    #    then the recent ones. This question isn't saved yet, so it isn't
    #    part of them.
    chat_history = await load_chat_history(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
    )

    # 2. Prepare initial graph state.
    initial_state = {
        "question": question,
        "chat_history": chat_history,
        "metadata_filter": metadata_filter,
        "chunks": [],
        "context": "",
        "answer": "",
    }

    # 3. Execute the LangGraph workflow.
    result = await graph.ainvoke(
        initial_state,
        config={
            "configurable": {
                "thread_id": str(conversation_id),
            }
        },
        context=RAGContext(conn=conn),
    )

    # 4. Save the question and answer only after the graph succeeded, so a
    #    failed run leaves no question without an answer in the history.
    await save_turn(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
        question=result["question"],
        answer=result["answer"],
    )

    # 5. Prepare source references.
    sources = [
        {
            "chunk_id": str(chunk["id"]),
            "document_id": str(chunk["document_id"]),
            "filename": chunk["filename"],
            "page_number": chunk["metadata"].get("page_number"),
            "content": chunk["content"],
        }
        for chunk in result["chunks"]
    ]

    return {
        "answer": result["answer"],
        "sources": sources,
    }
