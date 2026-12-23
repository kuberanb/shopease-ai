
from ai_service.graphs.rag.state import RAGState
import asyncpg
from typing import Any
from ai_service.services.retrieval_service import retrieve_relevant_chunks
from ai_service.services.answer_service import generate_answer

async def analyze_query(state:RAGState)-> dict:
    """Validate and prepare the user's question."""

    question = state['question'].strip()

    return{
        "question":question
    }


async def retrieve(state:RAGState,conn:asyncpg.Connection)-> dict[str,Any]:
    """Retrieve relevant document chunks."""

    chunks = await retrieve_relevant_chunks(conn=conn,question=state['question'],metadata_filter=state["metadata_filter"],)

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
    )

    return {
        "answer": answer,
    }