
from fastapi import FastAPI

from ai_service.core.lifespan import lifespan
from ai_service.api.routes.health import router as health_router


app = FastAPI(
    title="Shopease ai service",
    lifespan=lifespan
)

app.include_router(health_router)
