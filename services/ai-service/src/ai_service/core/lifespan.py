
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from ai_service.core.config import get_settings
from ai_service.core.db import open_pool
from ai_service.graphs.rag.graph import build_rag_graph


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    settings = get_settings()
    database_url = settings.rag_database_url.get_secret_value()

    async with open_pool() as pool:
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            await checkpointer.setup()

            app.state.pool = pool
            app.state.checkpointer = checkpointer
            app.state.rag_graph = build_rag_graph(
                checkpointer=checkpointer
            )

            yield
