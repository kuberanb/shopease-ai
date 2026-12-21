"""Creates the app. Start it with: uv run uvicorn src.main:app --reload"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api import api
from src.core.config import get_settings
from src.core.database import create_pool
from src.core.exceptions import EXCEPTION_HANDLERS
from src.core.logging import setup_logging
from src.core.middleware import build_middleware
from src.core.redis import create_redis
from src.core.storage import ImageFiles, image_folder
from src.modules.health.router import router as health


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with create_pool() as pool, create_redis() as redis:
        app.state.pool = pool
        app.state.redis = redis
        yield


def create_app() -> FastAPI:
    setup_logging()
    settings = get_settings()
    app = FastAPI(
        title="ShopEase API",
        lifespan=lifespan,
        middleware=build_middleware(settings),
        exception_handlers=EXCEPTION_HANDLERS,
        # Otherwise an extra "/" at the end of a URL returns a redirect without our format.
        redirect_slashes=False,
        # No openapi_url also means no /docs and no /redoc.
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.include_router(health)
    app.include_router(api)
    app.mount("/media/products", ImageFiles(directory=image_folder()))
    return app


app = create_app()
