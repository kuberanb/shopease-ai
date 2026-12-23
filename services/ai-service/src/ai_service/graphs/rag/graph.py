from dataclasses import dataclass

import asyncpg
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from ai_service.graphs.rag.nodes import (
    analyze_query,
    build_context,
    generate,
    retrieve,
)
from ai_service.graphs.rag.state import RAGState


@dataclass
class RAGContext:
    conn: asyncpg.Connection


async def retrieve_node(
    state: RAGState,
    runtime: Runtime[RAGContext],
) -> dict:
    return await retrieve(
        state,
        runtime.context.conn,
    )


def build_rag_graph(checkpointer):
    builder = StateGraph(
        RAGState,
        context_schema=RAGContext,
    )

    builder.add_node("analyze_query", analyze_query)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("build_context", build_context)
    builder.add_node("generate", generate)

    builder.add_edge(START, "analyze_query")
    builder.add_edge("analyze_query", "retrieve")
    builder.add_edge("retrieve", "build_context")
    builder.add_edge("build_context", "generate")
    builder.add_edge("generate", END)

    return builder.compile(checkpointer=checkpointer)