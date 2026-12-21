from hypothesis import given

from helpers import parse_url
from strategies import package_urls


@given(url=package_urls())
def test_package_url_matching(url: str) -> None:
    assert parse_url(url) == url
