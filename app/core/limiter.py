"""
Shared slowapi Limiter instance.

Kept in its own module (rather than defined in main.py) so that both
main.py (to register it on app.state) and routers/profile.py (to decorate
the endpoint) can import it without a circular import.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

settings = get_settings()

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])
