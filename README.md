# LinkedIn Profile API

A hosted API that accepts a LinkedIn profile URL and returns structured
profile data as JSON.

## Quick start

```bash
# 1. Clone and enter the repo
git clone <your-repo-url>
cd linkedin-profile-api

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) copy the example env file and adjust
cp .env.example .env

# 4. Run it
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`. Interactive docs (Swagger UI)
are at `http://localhost:8000/docs`.

### Or with Docker

```bash
docker compose up --build
```

### Try it

```bash
curl "http://localhost:8000/api/v1/profile?url=https://www.linkedin.com/in/satyanadella"
```

```bash
curl http://localhost:8000/healthz
```

### Run the tests

```bash
pip install -r requirements.txt
pytest -v
```

22 tests covering URL parsing, the data client, caching, and the full API
surface (all passing).

---

## API documentation

### `GET /api/v1/profile`

| Query param | Type | Required | Description |
|---|---|---|---|
| `url` | string | yes | A LinkedIn profile URL, e.g. `https://www.linkedin.com/in/satyanadella` |
| `refresh` | bool | no | If `true`, bypasses the cache and forces a fresh lookup. Default `false`. |

Accepted URL formats: with or without `www.`, with or without a trailing
slash, with query params (`?trk=...`), with locale subdomains
(`in.linkedin.com`, `uk.linkedin.com`, etc.), and bare domains without a
scheme (`linkedin.com/in/...`).

**200 response** — see `app/models/profile.py` for the full schema. Shape:

```json
{
  "public_identifier": "satyanadella",
  "name": "Satya Nadella",
  "headline": "Chairman and CEO at Microsoft",
  "location": "Redmond, Washington, United States",
  "about": "Leading Microsoft's mission to empower every person and organization on the planet to achieve more.",
  "experience": [
    {
      "title": "Chairman and CEO",
      "company": "Microsoft",
      "location": "Redmond, WA",
      "start_date": "Feb 2014",
      "end_date": null,
      "is_current": true,
      "description": null
    }
  ],
  "education": [
    {
      "school": "University of Chicago Booth School of Business",
      "degree": "MBA",
      "field_of_study": null,
      "start_year": "1996",
      "end_year": "1997"
    }
  ],
  "skills": ["Cloud Computing", "Business Strategy"],
  "certifications": [],
  "languages": ["English"],
  "profile_image": { "url": "...", "width": 400, "height": 400 },
  "banner_image": null,
  "source": "mock",
  "fetched_at": "2026-08-30T12:00:00Z"
}
```

`source` is one of `mock`, `cache`, or `live`, so a consumer can always tell
whether a given response came fresh from the data source, from the
in-process cache, or (once implemented) a live upstream.

**Error responses:**

| Status | Meaning |
|---|---|
| 400 | URL isn't a well-formed `linkedin.com/in/...` URL |
| 404 | Profile identifier not found |
| 422 | Missing/malformed query params (FastAPI validation) |
| 429 | Rate limited — either by this API's own limiter, or (in a live implementation) by the upstream source |
| 502 | Upstream fetch failed for another reason |

### `GET /healthz`

Returns service status, current data-source mode, and current cache size.
Used by the Docker `HEALTHCHECK` and suitable for load-balancer health
probes.

### Auth

If the `API_KEY` environment variable is set, every request must include a
matching `X-API-Key` header, or the API returns 401. If `API_KEY` is unset
(the default), auth is disabled — useful for local development and
grading.

### Rate limiting

Configurable via `RATE_LIMIT` (default `30/minute`), enforced per client IP.

---

## Approach

The core design decision in this project is separating **"the API service"**
from **"where profile data comes from."** Everything — routing, request
validation, the response schema, caching, rate limiting, error handling,
auth — depends only on an abstract `LinkedInClient` interface
(`app/clients/base.py`):

```python
class LinkedInClient(ABC):
    async def get_profile(self, public_identifier: str) -> ProfileResponse: ...
    async def close(self) -> None: ...
```

Two implementations of that interface exist:

- **`MockLinkedInClient`** (`app/clients/mock_client.py`) — the client this
  submission actually runs on. It returns realistic, schema-correct profile
  data: a small set of real fixture profiles for well-known public figures,
  plus deterministic, hash-seeded synthetic data for any other identifier
  (so the same input always produces the same output, which makes caching
  and tests meaningful).
- **`VoyagerLinkedInClient`** (`app/clients/voyager_client.py`) — a
  documented interface stub for a real, credential-based data source. See
  "Known limitations" below for why it's a stub rather than a working
  implementation, and what filling it in for real would actually require.

Which client is active is controlled by one environment variable
(`LINKEDIN_CLIENT_MODE`), read once in `app/clients/factory.py`. Nothing
else in the codebase needs to know or care which one is running.

Around that core, the service does the things a real hosted API needs
regardless of where the data comes from:

- **URL parsing** (`app/core/url_parser.py`) that accepts the realistic
  variety of ways someone pastes a LinkedIn URL, and cleanly rejects
  anything that isn't a `linkedin.com/in/...` profile URL — including
  lookalike hosts like `evil-linkedin.com`.
- **Caching** (`app/core/cache.py`) — an in-process TTL cache keyed by
  normalized public identifier, with a `refresh=true` override. It's a
  thin wrapper around `cachetools.TTLCache` specifically so swapping to
  Redis for a multi-instance deployment later is a one-file change.
- **Consistent error mapping** — every client-side failure mode
  (`ProfileNotFoundError`, `RateLimitedByUpstreamError`, `ProfileFetchError`)
  maps to a specific HTTP status in one place (`app/routers/profile.py`),
  so behavior is predictable and testable rather than ad hoc.
- **Rate limiting and optional auth**, both off-by-default-friendly for
  local dev, both real for a production deployment.
- **Tests that exercise real behavior**, not just imports: URL parsing edge
  cases, deterministic client output, cache-hit vs. cache-miss vs. refresh,
  and full HTTP-level integration tests via `TestClient`.

---

## Known limitations

**The `voyager` client mode is not implemented, on purpose.** A working
implementation of "hit LinkedIn's internal Voyager API directly with a
scraped session cookie" would mean authenticating as a real LinkedIn user
and replaying LinkedIn's private, unofficial endpoints to pull arbitrary
third-party profile data — outside any LinkedIn-sanctioned integration
path. That's a direct violation of LinkedIn's Terms of Service and the
specific pattern LinkedIn has pursued litigation over (e.g. *hiQ Labs v.
LinkedIn*; LinkedIn's 2023 lawsuit against Proxycurl-style scraping
services). I chose not to ship that, independent of how this assignment is
scoped.

What's in the repo instead is the honest version of that answer:

- A fully working, well-architected API service, exercised end-to-end by
  the mock client and the test suite — this is the majority of the actual
  engineering effort in this assignment (routing, schema design, caching,
  error handling, rate limiting, auth, deployment, testing).
- A real integration seam (`LinkedInClient`) that a legitimate data source
  could be dropped into with zero changes anywhere else in the codebase.
- Documentation, in `app/clients/voyager_client.py`, of the two realistic
  legitimate paths to real LinkedIn data (LinkedIn's official Partner APIs,
  requiring a signed partnership agreement; or a user-consented OAuth flow
  that only ever returns the *consenting user's own* profile, not arbitrary
  third-party profiles) — and why neither of those actually satisfies "any
  public profile URL," which is itself the honest technical answer to what
  the assignment as scoped is asking for.

**Other limitations, independent of the above:**

- The cache is in-process and per-instance; running multiple replicas
  behind a load balancer means each replica has its own cache (not shared)
  — fine for this submission's scale, but would need a Redis-backed cache
  for a real multi-instance production deployment.
- The mock client's fixture set is small (a couple of real public
  profiles); everything else is synthesized, so it's realistic in shape
  but not real LinkedIn content.
- Rate limiting is per-IP and in-memory (via `slowapi`), so it resets on
  restart and isn't shared across instances — same caveat as the cache.

---

## Project structure

```
app/
  main.py                  FastAPI app, middleware, exception handlers
  core/
    config.py               Settings (env-var driven)
    auth.py                 Optional API key dependency
    cache.py                TTL cache wrapper
    limiter.py              Shared rate limiter instance
    url_parser.py            LinkedIn URL validation/parsing
  clients/
    base.py                  Abstract LinkedInClient interface + exceptions
    mock_client.py            Working mock data source (default)
    voyager_client.py         Documented, intentionally unimplemented stub
    factory.py                 Picks the active client from config
  models/
    profile.py                 Pydantic response schema
  routers/
    profile.py                  GET /api/v1/profile
    health.py                   GET /healthz
  tests/
    test_url_parser.py
    test_mock_client.py
    test_api.py
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```
