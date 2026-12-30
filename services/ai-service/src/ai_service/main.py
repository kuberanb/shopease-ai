
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_service.core.auth import require_admin
from ai_service.core.config import get_settings
from ai_service.core.lifespan import lifespan
from ai_service.api.routes.health import router as health_router
from ai_service.api.routes.documents import router as documents_router
from ai_service.api.routes.ask import router as ask_router

app = FastAPI(
    title="Shopease ai service",
    lifespan=lifespan
)

# The website calls /documents (admin page) and /ask (support chat) from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health_router)
# The role is checked here, so a new document endpoint can't be left open by mistake.
app.include_router(
    documents_router,
    prefix="/api/v1",
    dependencies=[Depends(require_admin)],
)
app.include_router(ask_router, prefix="/api/v1")
