"""
Response schema for the LinkedIn Profile API.

Design notes:
- All list fields default to an empty list rather than None, so consumers
  never have to null-check before iterating.
- Every nested object models a real, independently-paginated section of a
  LinkedIn profile (experience, education, certifications), because in the
  real Voyager API these are frequently separate calls, not a single blob.
- `source` and `fetched_at` are included so API consumers can distinguish
  live vs. cached vs. mock data at a glance, and can build sane cache
  invalidation logic on their side.
"""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, HttpUrl


class DataSource(str, Enum):
    MOCK = "mock"
    CACHE = "cache"
    LIVE = "live"


class Experience(BaseModel):
    title: str
    company: str
    location: str | None = None
    start_date: str | None = None  # kept as free text: LinkedIn dates are often "Jan 2020"
    end_date: str | None = None    # None + is_current=True means "Present"
    is_current: bool = False
    description: str | None = None


class Education(BaseModel):
    school: str
    degree: str | None = None
    field_of_study: str | None = None
    start_year: str | None = None
    end_year: str | None = None


class Certification(BaseModel):
    name: str
    issuing_organization: str | None = None
    issue_date: str | None = None
    credential_id: str | None = None
    credential_url: HttpUrl | None = None


class ProfileImage(BaseModel):
    url: HttpUrl
    width: int | None = None
    height: int | None = None


class ProfileResponse(BaseModel):
    public_identifier: str = Field(..., description="The vanity slug from the profile URL")
    name: str
    headline: str | None = None
    location: str | None = None
    about: str | None = None

    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    profile_image: ProfileImage | None = None
    banner_image: ProfileImage | None = None

    source: DataSource
    fetched_at: datetime

    model_config = {
        "json_schema_extra": {
            "example": {
                "public_identifier": "satyanadella",
                "name": "Satya Nadella",
                "headline": "Chairman and CEO at Microsoft",
                "location": "Redmond, Washington, United States",
                "about": "Leading Microsoft's mission to empower every person "
                "and organization on the planet to achieve more.",
                "experience": [
                    {
                        "title": "Chairman and CEO",
                        "company": "Microsoft",
                        "location": "Redmond, WA",
                        "start_date": "Feb 2014",
                        "end_date": None,
                        "is_current": True,
                        "description": None,
                    }
                ],
                "education": [
                    {
                        "school": "University of Chicago Booth School of Business",
                        "degree": "MBA",
                        "field_of_study": None,
                        "start_year": "1996",
                        "end_year": "1997",
                    }
                ],
                "skills": ["Cloud Computing", "Business Strategy"],
                "certifications": [],
                "languages": ["English"],
                "profile_image": {
                    "url": "https://example.com/mock-images/satyanadella.jpg",
                    "width": 400,
                    "height": 400,
                },
                "banner_image": None,
                "source": "mock",
                "fetched_at": "2026-08-30T12:00:00Z",
            }
        }
    }


class ErrorResponse(BaseModel):
    error: str
    detail: str
    status_code: int
