import pytest

from app.core.url_parser import InvalidLinkedInUrlError, extract_public_identifier


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://www.linkedin.com/in/satyanadella", "satyanadella"),
        ("https://www.linkedin.com/in/satyanadella/", "satyanadella"),
        ("https://linkedin.com/in/satyanadella", "satyanadella"),
        ("http://linkedin.com/in/satyanadella?trk=abc", "satyanadella"),
        ("www.linkedin.com/in/satyanadella", "satyanadella"),
        ("linkedin.com/in/satyanadella", "satyanadella"),
        ("https://in.linkedin.com/in/satyanadella", "satyanadella"),
        ("https://www.linkedin.com/in/jane-doe-123456/", "jane-doe-123456"),
    ],
)
def test_extract_public_identifier_valid(url, expected):
    assert extract_public_identifier(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://www.google.com/in/satyanadella",
        "https://www.linkedin.com/company/microsoft",
        "https://www.linkedin.com/",
        "not a url at all",
        "https://evil-linkedin.com/in/satyanadella",
    ],
)
def test_extract_public_identifier_invalid(url):
    with pytest.raises(InvalidLinkedInUrlError):
        extract_public_identifier(url)
