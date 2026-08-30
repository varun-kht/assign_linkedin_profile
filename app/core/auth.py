"""
Optional API key authentication.

If API_KEY is set in the environment, every request must include a matching
X-API-Key header. If API_KEY is unset (e.g. for local dev / grading), auth
is skipped entirely so the API is trivially runnable out of the box.
"""
from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.api_key is None:
        return  # auth disabled
    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-API-Key header.",
        )
