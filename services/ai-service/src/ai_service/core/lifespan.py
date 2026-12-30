
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from ai_service.agent.rag.graph import build_rag_graph
from ai_service.agent.supervisor.graph import build_supervisor_graph
from ai_service.core.config import get_settings
from ai_service.core.db import open_pool
from ai_service.core.rate_limit import create_redis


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
        create_redis() as redis,
    ):
        # A pool replaces a broken connection. With a single connection, every
        # question would fail after a database restart. The settings in kwargs are
        # the ones that AsyncPostgresSaver needs.
        async with AsyncConnectionPool(
            database_url,
            min_size=1,
            max_size=4,
            open=False,
            check=AsyncConnectionPool.check_connection,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        ) as checkpoint_pool:
            # The type checker can't see that row_factory makes the rows dicts.
            checkpointer = AsyncPostgresSaver(checkpoint_pool)  # pyright: ignore[reportArgumentType]
            await checkpointer.setup()

            # Build the RAG graph. It never pauses, so it saves no checkpoints.
            rag_graph = build_rag_graph(
                checkpointer=False,
            )

            # Build the Supervisor graph.
            supervisor_graph = build_supervisor_graph(
                rag_graph=rag_graph,
                checkpointer=checkpointer,
            )

            app.state.pool = pool
            app.state.ecommerce_http = ecommerce_http
            app.state.redis = redis
            app.state.checkpointer = checkpointer

            app.state.rag_graph = rag_graph
            app.state.supervisor_graph = supervisor_graph

            yield
