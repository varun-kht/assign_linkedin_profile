from fastapi import APIRouter

from app.core.cache import profile_cache
from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz():
    settings = get_settings()
    return {
        "status": "ok",
        "environment": settings.environment,
        "linkedin_client_mode": settings.linkedin_client_mode,
        "cache_entries": len(profile_cache),
    }
