"""
Parses and validates LinkedIn profile URLs, extracting the public identifier.

Handles the realistic variety of formats a user might paste in:
  - https://www.linkedin.com/in/satyanadella/
  - https://linkedin.com/in/satyanadella
  - http://linkedin.com/in/satyanadella?trk=blah
  - www.linkedin.com/in/satyanadella
  - linkedin.com/in/satyanadella
  - Locale-prefixed hosts, e.g. https://in.linkedin.com/in/satyanadella
"""
import re
from urllib.parse import urlparse

_PROFILE_PATH_RE = re.compile(r"^/in/([A-Za-z0-9\-_%]+)/?$")
_ALLOWED_HOST_RE = re.compile(r"^([a-z]{2,3}\.)?linkedin\.com$", re.IGNORECASE)


class InvalidLinkedInUrlError(ValueError):
    pass


def extract_public_identifier(raw_url: str) -> str:
    """
    Returns the public identifier slug from a LinkedIn profile URL.
    Raises InvalidLinkedInUrlError if the URL is not a well-formed LinkedIn
    profile URL.
    """
    candidate = raw_url.strip()
    if not re.match(r"^https?://", candidate, re.IGNORECASE):
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)

    if not _ALLOWED_HOST_RE.match(parsed.netloc):
        raise InvalidLinkedInUrlError(
            f"'{raw_url}' is not a linkedin.com URL (host was '{parsed.netloc}')."
        )

    match = _PROFILE_PATH_RE.match(parsed.path)
    if not match:
        raise InvalidLinkedInUrlError(
            f"'{raw_url}' does not look like a profile URL. "
            "Expected a path like /in/<public-identifier>."
        )

    return match.group(1)
