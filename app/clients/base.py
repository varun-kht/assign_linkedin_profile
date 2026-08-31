"""
Client interface for fetching LinkedIn profile data.

The rest of the application (routers, caching, rate limiting) depends only
on this abstract interface, never on a concrete implementation. This is
what makes the data source swappable: `app/core/config.py` picks which
concrete client to instantiate based on `LINKEDIN_CLIENT_MODE`, and nothing
else in the codebase needs to change if that implementation changes.

Two concrete implementations ship in this repo:
  - MockLinkedInClient   (clients/mock_client.py)   -- always available
  - VoyagerLinkedInClient (clients/voyager_client.py) -- interface + docs only,
    intentionally not implemented. See its module docstring and the README's
    "Known Limitations" section for why.
"""
from abc import ABC, abstractmethod

from app.models.profile import ProfileResponse
import asyncio
from typing import Callable, TypeVar

class ProfileNotFoundError(Exception):
    """Raised when the requested profile does not exist or is not public."""


class ProfileFetchError(Exception):
    """Raised for any transport/parsing failure while fetching a profile."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class RateLimitedByUpstreamError(ProfileFetchError):
    """Raised when the upstream data source itself rate-limits/blocks us."""

    def __init__(self, message: str = "Upstream data source rate-limited this request."):
        super().__init__(message, status_code=429)


class LinkedInClient(ABC):
    """Abstract base class every profile data source must implement."""

    @abstractmethod
    async def get_profile(self, public_identifier: str) -> ProfileResponse:
        """
        Fetch a profile by its public identifier (the slug in
        linkedin.com/in/{public_identifier}).

        Must raise ProfileNotFoundError, RateLimitedByUpstreamError, or
        ProfileFetchError on failure rather than returning None/partial data,
        so callers can respond with correct HTTP status codes.
        """
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """Release any underlying network resources (e.g. an httpx.AsyncClient)."""
        raise NotImplementedError


T = TypeVar('T')

async def with_retries(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0
) -> T:
    """Retry with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return await func()
        except RateLimitedByUpstreamError:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(base_delay * (2 ** attempt))
        except ProfileFetchError:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(base_delay * (2 ** attempt))
    raise ProfileFetchError("Max retries exceeded")