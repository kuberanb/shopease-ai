
from typing import Any
from uuid import UUID, uuid4

import asyncpg

from ai_service.agent.rag.graph import RAGContext
from ai_service.services.conversation_context_service import (
    load_chat_history,
    save_turn,
)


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

    # 1. Load the existing conversation history.
    chat_history = await load_chat_history(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
    )

    # 2. Prepare the initial graph state.
    initial_state = {
        "question": question,
        "chat_history": chat_history,
        "metadata_filter": metadata_filter,
        "chunks": [],
        "context": "",
        "answer": "",
    }

    # 3. Execute the RAG graph.
    result = await graph.ainvoke(
        initial_state,
        config={
            "configurable": {
                "thread_id": str(conversation_id),
            }
        },
        context=RAGContext(conn=conn),
    )

    # 4. Save the question and answer after successful execution.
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


async def answer_policy_question(
    graph,
    conn: asyncpg.Connection,
    question: str,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> dict:
    """Run RAG for the Policy Agent without saving a conversation turn."""

    # 1. Prepare an independent graph state.
    initial_state = {
        "question": question,
        "chat_history": [],
        "metadata_filter": metadata_filter,
        "chunks": [],
        "context": "",
        "answer": "",
    }

    # 2. Execute the RAG graph with a unique thread ID.
    result = await graph.ainvoke(
        initial_state,
        config={
            "configurable": {
                "thread_id": f"policy:{uuid4()}",
            }
        },
        context=RAGContext(conn=conn),
    )

    # 3. Prepare source references.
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
