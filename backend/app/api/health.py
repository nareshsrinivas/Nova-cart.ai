from fastapi import APIRouter

from app.schemas.schemas import HealthResponse

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("", response_model=HealthResponse)
async def health():
    return HealthResponse(status="healthy")
