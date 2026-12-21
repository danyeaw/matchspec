from hypothesis import given, strategies as st

from helpers import append_trailing, parse_url
from strategies import (
    COMMENT_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    package_urls,
)


@given(
    url=package_urls(),
    leading=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_package_url_matching(
    url: str,
    leading: str,
    spaces: str,
    comment: str,
) -> None:
    spec = f"{leading}{append_trailing(url, spaces, comment)}"
    assert parse_url(spec) == url
