
from ai_service.graphs.rag.state import RAGState
import asyncpg
from typing import Any
from ai_service.services.retrieval_service import retrieve_relevant_chunks
from ai_service.services.answer_service import generate_answer
from ai_service.services.query_service import rewrite_query

async def analyze_query(state: RAGState) -> dict:
    """Validate the question and prepare a standalone retrieval query."""

    question = state["question"].strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    retrieval_query = await rewrite_query(
        question=question,
        chat_history=state["chat_history"],
    )

    return {
        "question": question,
        "retrieval_query": retrieval_query,
    }


async def retrieve(state:RAGState,conn:asyncpg.Connection)-> dict[str,Any]:
    """Retrieve relevant document chunks."""

    chunks = await retrieve_relevant_chunks(conn=conn,question=state["retrieval_query"],metadata_filter=state["metadata_filter"],)

    return{
        "chunks":chunks
    }


def build_context(state:RAGState)->dict:
    """Build LLM context from retrieved document chunks."""

    context_parts = []

    for chunk in state["chunks"]:
        page_number = chunk["metadata"].get("page_number")
        source_details = f"Document: {chunk['filename']}"

        if page_number is not None:
            source_details += f"\nPage: {page_number}"

        context_parts.append(f"""
{source_details}

Content:
{chunk["content"]}""")

    return{
         "context": "\n\n".join(context_parts)
    }

async def generate(state: RAGState) -> dict:
    """Generate an answer using retrieved document context."""

    answer = await generate_answer(
        question=state["question"],
        context=state["context"],
        standalone_question=state["retrieval_query"],
    )

    return {
        "answer": answer,
    }