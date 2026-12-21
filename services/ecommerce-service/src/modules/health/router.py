from fastapi import APIRouter

from src.core.dependencies import Pool, RedisClient
from src.core.responses import ApiResponse
from src.modules.health import service
from src.modules.health.schemas import Readiness

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live")
async def live() -> ApiResponse[None]:
    return ApiResponse(message="The service is running")


@router.get("/ready")
async def ready(pool: Pool, redis: RedisClient) -> ApiResponse[Readiness]:
    readiness = await service.check_readiness(pool, redis)
    return ApiResponse(message="The service is ready", data=readiness)
