
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from ai_service.agent.rag.graph import build_rag_graph
from ai_service.agent.supervisor.graph import build_supervisor_graph
from ai_service.core.config import get_settings
from ai_service.core.db import open_pool


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    settings = get_settings()
    database_url = settings.rag_database_url.get_secret_value()

    async with (
        open_pool() as pool,
        httpx.AsyncClient(
            base_url=settings.ecommerce_api_url,
            timeout=settings.ecommerce_timeout_seconds,
        ) as ecommerce_http,
    ):
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            await checkpointer.setup()

            # Build the RAG graph.
            rag_graph = build_rag_graph(
                checkpointer=checkpointer,
            )

            # Build the Supervisor graph.
            supervisor_graph = build_supervisor_graph(
                rag_graph=rag_graph,
                checkpointer=checkpointer,
            )

            app.state.pool = pool
            app.state.ecommerce_http = ecommerce_http
            app.state.checkpointer = checkpointer

            app.state.rag_graph = rag_graph
            app.state.supervisor_graph = supervisor_graph

            yield
