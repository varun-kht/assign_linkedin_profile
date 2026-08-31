"""
Selects the concrete LinkedInClient implementation based on settings.

This is the single place in the codebase that knows about concrete client
classes. Routers and services depend only on the LinkedInClient interface.
"""
from functools import lru_cache

from app.clients.base import LinkedInClient
from app.clients.mock_client import MockLinkedInClient
from app.core.config import get_settings


@lru_cache
def get_linkedin_client() -> LinkedInClient:
    settings = get_settings()
    
    if settings.linkedin_client_mode == "mock":
        return MockLinkedInClient()
    
    if settings.linkedin_client_mode == "voyager":
        from app.clients.voyager_client import VoyagerLinkedInClient
        return VoyagerLinkedInClient(
            session_cookie=settings.linkedin_session_cookie,
            user_agent=settings.linkedin_user_agent,
        )
    
    raise ValueError(f"Unknown LINKEDIN_CLIENT_MODE '{settings.linkedin_client_mode}'")