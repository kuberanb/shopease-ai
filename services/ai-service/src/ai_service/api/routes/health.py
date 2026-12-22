
from fastapi import APIRouter, Depends

from ai_service.core.db import Connection
from ai_service.core.dependencies import get_db

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live")
async def liveness():
    return {"status": "alive"}


@router.get("/ready")
async def readiness(conn: Connection = Depends(get_db)):
    await conn.fetchval("SELECT 1")
    return {
        "status": "ready",
        "database": "connected",
    }
