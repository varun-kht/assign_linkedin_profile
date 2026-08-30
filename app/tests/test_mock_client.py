import pytest

from app.clients.base import ProfileNotFoundError
from app.clients.mock_client import MockLinkedInClient
from app.models.profile import DataSource


@pytest.mark.asyncio
async def test_fixture_profile_returns_expected_data():
    client = MockLinkedInClient()
    profile = await client.get_profile("satyanadella")
    assert profile.name == "Satya Nadella"
    assert profile.source == DataSource.MOCK
    assert len(profile.experience) >= 1


@pytest.mark.asyncio
async def test_arbitrary_identifier_is_deterministic():
    client = MockLinkedInClient()
    first = await client.get_profile("some-random-person")
    second = await client.get_profile("some-random-person")
    # Same identifier -> same synthesized company/title/school every time.
    assert first.headline == second.headline
    assert first.experience[0].company == second.experience[0].company


@pytest.mark.asyncio
async def test_not_found_raises():
    client = MockLinkedInClient()
    with pytest.raises(ProfileNotFoundError):
        await client.get_profile("does-not-exist")
