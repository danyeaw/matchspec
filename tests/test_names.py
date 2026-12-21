from hypothesis import given

from helpers import append_trailing, parse_name
from strategies import (
    COMMENT_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    TRAILING_SPACES_STRATEGY,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_basic_name_matching(name: str, spaces: str, comment: str) -> None:
    spec = append_trailing(name, spaces, comment)
    assert parse_name(spec) == name
