
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_service.core.config import get_settings
from ai_service.core.lifespan import lifespan
from ai_service.api.routes.health import router as health_router
from ai_service.api.routes.documents import router as documents_router
from ai_service.api.routes.ask import router as ask_router

app = FastAPI(
    title="Shopease ai service",
    lifespan=lifespan
)

# The admin page of the website calls /documents from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health_router)
app.include_router(documents_router, prefix="/api/v1")
app.include_router(ask_router, prefix="/api/v1")
