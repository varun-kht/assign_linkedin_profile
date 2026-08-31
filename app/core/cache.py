"""
Simple in-process TTL cache for profile lookups.

Keeping this as a thin, swappable wrapper (rather than importing cachetools
directly everywhere) means moving to Redis for multi-instance deployments
later is a one-file change: reimplement ProfileCache against Redis and keep
the same get/set interface.
"""
from cachetools import TTLCache

from app.core.config import get_settings
from app.models.profile import ProfileResponse
import redis.asyncio as redis
from typing import Optional

class ProfileCache:
    def __init__(self, maxsize: int, ttl_seconds: int):
        self._cache: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl_seconds)

    def get(self, key: str) -> ProfileResponse | None:
        return self._cache.get(key)

    def set(self, key: str, value: ProfileResponse) -> None:
        self._cache[key] = value

    def __len__(self) -> int:
        return len(self._cache)


_settings = get_settings()
profile_cache = ProfileCache(maxsize=_settings.cache_max_size, ttl_seconds=_settings.cache_ttl_seconds)



class RedisProfileCache:
    """Redis-backed cache for multi-instance deployments."""
    
    def __init__(self, redis_url: str, ttl_seconds: int):
        self.redis = redis.from_url(redis_url, decode_responses=True)
        self.ttl = ttl_seconds
    
    async def get(self, key: str) -> Optional[ProfileResponse]:
        import json
        data = await self.redis.get(f"profile:{key}")
        if data:
            return ProfileResponse.model_validate_json(data)
        return None
    
    async def set(self, key: str, value: ProfileResponse) -> None:
        await self.redis.setex(
            f"profile:{key}",
            self.ttl,
            value.model_dump_json()
        )