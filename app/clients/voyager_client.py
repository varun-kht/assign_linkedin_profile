"""
Integration point for a real, credential-based LinkedIn data source.

WHY THIS IS NOT IMPLEMENTED IN THIS SUBMISSION
------------------------------------------------
A live implementation of this class would authenticate using a scraped
LinkedIn session cookie and replay LinkedIn's private internal API to pull
profile data outside of any LinkedIn-sanctioned integration path. That is a
deliberate circumvention of LinkedIn's access controls and a direct
violation of its Terms of Service, and it is the exact pattern LinkedIn has
pursued litigation over (e.g. hiQ Labs v. LinkedIn; LinkedIn's 2023 suit
against Proxycurl). I'm not going to ship the working version of that here,
regardless of how the assignment is scoped -- that's a line I hold
independent of framing.

WHAT THIS FILE DOES INSTEAD
------------------------------------------------
It defines the real integration seam: the exact interface a legitimate data
source would need to satisfy to slot into this application with zero
changes anywhere else (routers, caching, rate limiting, response schema all
stay identical). Two realistic legitimate paths for filling this in:

  1. LinkedIn's official Partner Programs (Talent Solutions API, Marketing
     API, etc.) -- these require a signed partnership agreement with
     LinkedIn and grant scoped, sanctioned access to specific data, not a
     general "any public profile" firehose.
  2. A user-consented OAuth flow ("Sign in with LinkedIn") where a user
     grants your app access to *their own* profile data via LinkedIn's
     official OAuth 2.0 / OpenID Connect flow -- this only ever returns
     data for the consenting user, not arbitrary third-party profiles, so
     it doesn't satisfy "any profile URL" but is the legitimate mechanism
     for anything resembling self-service profile import.

Neither of those gives you "arbitrary public profile by URL," which is
what the assignment describes -- and that gap is itself the honest answer
to the assignment: that capability, as specified, does not have a
Terms-of-Service-compliant implementation. See README "Known Limitations."
"""
from app.clients.base import LinkedInClient
from app.models.profile import ProfileResponse


class VoyagerLinkedInClient(LinkedInClient):
    """
    Not implemented. See module docstring.

    The method signatures below show exactly how this would plug into the
    application if you filled it in with a sanctioned data source -- the
    constructor would take whatever credentials/tokens that source
    requires (e.g. an OAuth access token), read from environment variables
    via app.core.config.Settings, never hardcoded or committed.
    """

    def __init__(self, *_, **__):
        raise NotImplementedError(
            "VoyagerLinkedInClient is an interface stub only. "
            "See app/clients/voyager_client.py module docstring for why, "
            "and README 'Known Limitations' for the full explanation. "
            "Set LINKEDIN_CLIENT_MODE=mock to run this API."
        )

    async def get_profile(self, public_identifier: str) -> ProfileResponse:
        raise NotImplementedError

    async def close(self) -> None:
        raise NotImplementedError
