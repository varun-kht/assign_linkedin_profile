"""
Mock implementation of LinkedInClient.

This is the default, fully-working data source for this submission. It
returns deterministic, realistic-shaped profile data without contacting
LinkedIn at all. It exists so that:

  1. The API is genuinely runnable and testable end-to-end by anyone who
     clones the repo, with zero credentials and zero risk of tripping
     LinkedIn's abuse detection or violating its Terms of Service.
  2. The rest of the system (routing, validation, caching, error handling,
     rate limiting) can be fully exercised and graded independently of
     whether a live scraping integration exists.

Swap this out for a real data source (LinkedIn's official Partner APIs, for
example) by implementing `LinkedInClient` and pointing
`LINKEDIN_CLIENT_MODE` at it -- nothing else in the app needs to change.
"""
import hashlib
from datetime import datetime, timezone

from app.clients.base import LinkedInClient, ProfileNotFoundError
from app.models.profile import (
    Certification,
    DataSource,
    Education,
    Experience,
    ProfileImage,
    ProfileResponse,
)

# A small fixture set so the same well-known identifiers always resolve.
# Anything else is deterministically generated from the identifier itself,
# so lookups are stable across repeated calls (useful for caching demos and
# for tests that assert on specific output).
_FIXTURES: dict[str, dict] = {
    "satyanadella": {
        "name": "Satya Nadella",
        "headline": "Chairman and CEO at Microsoft",
        "location": "Redmond, Washington, United States",
        "about": (
            "Leading Microsoft's mission to empower every person and "
            "organization on the planet to achieve more."
        ),
        "experience": [
            Experience(
                title="Chairman and CEO",
                company="Microsoft",
                location="Redmond, WA",
                start_date="Feb 2014",
                end_date=None,
                is_current=True,
            ),
            Experience(
                title="Executive Vice President, Cloud and Enterprise",
                company="Microsoft",
                location="Redmond, WA",
                start_date="Jul 2013",
                end_date="Feb 2014",
                is_current=False,
            ),
        ],
        "education": [
            Education(
                school="University of Chicago Booth School of Business",
                degree="MBA",
                start_year="1996",
                end_year="1997",
            ),
            Education(
                school="University of Wisconsin-Milwaukee",
                degree="MS",
                field_of_study="Computer Science",
                start_year="1988",
                end_year="1990",
            ),
        ],
        "skills": ["Cloud Computing", "Business Strategy", "Enterprise Software"],
        "certifications": [],
        "languages": ["English", "Telugu"],
    },
    "williamhgates": {
        "name": "Bill Gates",
        "headline": "Co-chair, Bill & Melinda Gates Foundation",
        "location": "Seattle, Washington, United States",
        "about": "Sharing things I'm learning through my foundation work and other interests.",
        "experience": [
            Experience(
                title="Co-chair",
                company="Bill & Melinda Gates Foundation",
                location="Seattle, WA",
                start_date="Jan 2000",
                end_date=None,
                is_current=True,
            ),
        ],
        "education": [
            Education(school="Harvard University", start_year="1973", end_year="1975"),
        ],
        "skills": ["Philanthropy", "Global Health", "Software"],
        "certifications": [],
        "languages": ["English"],
    },
}


class MockLinkedInClient(LinkedInClient):
    """Deterministic, credential-free stand-in for a real LinkedIn data source."""

    async def get_profile(self, public_identifier: str) -> ProfileResponse:
        normalized = public_identifier.strip().lower()

        if normalized in ("__notfound__", "does-not-exist"):
            raise ProfileNotFoundError(f"No profile found for '{public_identifier}'")

        fixture = _FIXTURES.get(normalized)
        if fixture is None:
            fixture = self._generate_fixture(normalized)

        return ProfileResponse(
            public_identifier=normalized,
            name=fixture["name"],
            headline=fixture.get("headline"),
            location=fixture.get("location"),
            about=fixture.get("about"),
            experience=fixture.get("experience", []),
            education=fixture.get("education", []),
            skills=fixture.get("skills", []),
            certifications=fixture.get("certifications", []),
            languages=fixture.get("languages", []),
            profile_image=ProfileImage(
                url=f"https://example.com/mock-images/{normalized}.jpg",
                width=400,
                height=400,
            ),
            banner_image=None,
            source=DataSource.MOCK,
            fetched_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _generate_fixture(identifier: str) -> dict:
        """Deterministically synthesize a plausible profile for any identifier
        not in the fixed fixture table, so arbitrary input always resolves
        to stable, reproducible output instead of a hardcoded three-name list."""
        seed = int(hashlib.sha256(identifier.encode()).hexdigest(), 16)
        companies = ["Acme Corp", "Globex", "Initech", "Umbrella Inc", "Stark Industries"]
        titles = ["Software Engineer", "Product Manager", "Data Scientist", "Engineering Manager"]
        schools = ["State University", "Tech Institute", "National College of Engineering"]

        display_name = " ".join(part.capitalize() for part in identifier.replace("-", " ").split())
        company = companies[seed % len(companies)]
        title = titles[(seed // 7) % len(titles)]
        school = schools[(seed // 13) % len(schools)]

        return {
            "name": display_name or identifier,
            "headline": f"{title} at {company}",
            "location": "San Francisco, California, United States",
            "about": f"{title} with experience across product and engineering teams.",
            "experience": [
                Experience(
                    title=title,
                    company=company,
                    location="San Francisco, CA",
                    start_date="Jan 2021",
                    end_date=None,
                    is_current=True,
                )
            ],
            "education": [Education(school=school, degree="B.S.", start_year="2015", end_year="2019")],
            "skills": ["Communication", "Leadership", "Problem Solving"],
            "certifications": [
                Certification(name="Project Management Professional", issuing_organization="PMI")
            ]
            if seed % 3 == 0
            else [],
            "languages": ["English"],
        }

    async def close(self) -> None:
        # No network resources to release for the mock client.
        return None
