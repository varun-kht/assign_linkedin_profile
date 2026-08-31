"""
Centralized application settings.

All configuration is sourced from environment variables (optionally via a
local .env file that is NOT committed to the repository). No secrets or
credentials are hardcoded anywhere in this codebase.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- General ---
    app_name: str = "LinkedIn Profile API"
    environment: str = "development"  # development | production
    api_key: str | None = None  # if set, required via X-API-Key header for all requests

    # --- Data source mode ---
    # "mock"      -> deterministic fixture data, safe for local dev / grading / CI
    # "voyager"   -> real LinkedIn internal API integration point (see linkedin_client.py).
    #                Intentionally NOT implemented in this submission; see README
    #                "Known Limitations" for the reasoning.
    linkedin_client_mode: str = "mock"

    # --- Caching ---
    cache_ttl_seconds: int = 60 * 60 * 6  # 6 hours
    cache_max_size: int = 2048

    # --- Rate limiting ---
    rate_limit: str = "30/minute"

    # --- Optional real-credential placeholders (never used by mock client) ---
    linkedin_session_cookie: str | None = None  # LI_AT value, injected via env only
    linkedin_session_cookie: str | None = None  # LI_AT cookie
    linkedin_user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    linkedin_scrape_timeout: int = 30
    linkedin_max_retries: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
