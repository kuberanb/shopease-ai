
from fastapi import FastAPI

from ai_service.core.lifespan import lifespan
from ai_service.api.routes.health import router as health_router
from ai_service.api.routes.documents import router as documents_router
from ai_service.api.routes.ask import router as ask_router

app = FastAPI(
    title="Shopease ai service",
    lifespan=lifespan
)

app.include_router(health_router)
app.include_router(documents_router, prefix="/api/v1")
app.include_router(ask_router, prefix="/api/v1")
