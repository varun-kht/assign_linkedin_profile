import logging
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.clients.base import (
    LinkedInClient,
    ProfileFetchError,
    ProfileNotFoundError,
    RateLimitedByUpstreamError,
)
from app.clients.factory import get_linkedin_client
from app.core.auth import require_api_key
from app.core.cache import profile_cache
from app.core.config import get_settings
from app.core.limiter import limiter
from app.core.url_parser import InvalidLinkedInUrlError, extract_public_identifier
from app.models.profile import DataSource, ErrorResponse, ProfileResponse

logger = logging.getLogger("linkedin_profile_api")

router = APIRouter(prefix="/api/v1", tags=["profile"])
_settings = get_settings()


@dataclass
class ProfileErrorMap:
    """Maps internal client exceptions to HTTP responses, kept in one place
    so status codes stay consistent across the API."""

    exc: Exception

    def to_http_exception(self) -> HTTPException:
        if isinstance(self.exc, ProfileNotFoundError):
            return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(self.exc))
        if isinstance(self.exc, RateLimitedByUpstreamError):
            return HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(self.exc))
        if isinstance(self.exc, ProfileFetchError):
            return HTTPException(status_code=self.exc.status_code, detail=str(self.exc))
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error while fetching profile.",
        )


@router.get(
    "/profile",
    response_model=ProfileResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Malformed or non-LinkedIn URL"},
        404: {"model": ErrorResponse, "description": "Profile not found"},
        429: {"model": ErrorResponse, "description": "Rate limited"},
        502: {"model": ErrorResponse, "description": "Upstream fetch failure"},
    },
    summary="Fetch a LinkedIn profile as structured JSON",
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(_settings.rate_limit)
async def get_profile(
    request: Request,
    url: str = Query(
        ...,
        description="A LinkedIn profile URL, e.g. https://www.linkedin.com/in/satyanadella",
        examples=["https://www.linkedin.com/in/satyanadella"],
    ),
    refresh: bool = Query(
        default=False, description="Bypass the cache and force a fresh lookup."
    ),
    client: LinkedInClient = Depends(get_linkedin_client),
) -> ProfileResponse:
    try:
        public_identifier = extract_public_identifier(url)
    except InvalidLinkedInUrlError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    cache_key = public_identifier.lower()

    if not refresh:
        cached = profile_cache.get(cache_key)
        if cached is not None:
            logger.info("cache hit for %s", cache_key)
            cached_copy = cached.model_copy(update={"source": DataSource.CACHE})
            return cached_copy

    try:
        profile = await client.get_profile(public_identifier)
    except (ProfileNotFoundError, RateLimitedByUpstreamError, ProfileFetchError) as exc:
        logger.warning("fetch failed for %s: %s", cache_key, exc)
        raise ProfileErrorMap(exc).to_http_exception() from exc
    except Exception as exc:  # noqa: BLE001 - convert unexpected errors to a safe 500
        logger.exception("unexpected error fetching %s", cache_key)
        raise ProfileErrorMap(exc).to_http_exception() from exc

    profile_cache.set(cache_key, profile)
    return profile
from app.clients.base import with_retries

@router.get("/profile")
async def get_profile(...):
    # ... existing code ...
    
    try:
        profile = await with_retries(
            lambda: client.get_profile(public_identifier),
            max_retries=settings.linkedin_max_retries
        )
    except (ProfileNotFoundError, RateLimitedByUpstreamError, ProfileFetchError) as exc:
        # ... error handling ...