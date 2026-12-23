from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ai_service.core.db import open_pool
from ai_service.graphs.rag.graph import build_rag_graph


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    async with open_pool() as pool:
        app.state.pool = pool

        app.state.rag_graph = build_rag_graph()

        yield