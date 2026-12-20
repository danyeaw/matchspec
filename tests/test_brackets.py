from hypothesis import given, strategies as st

from helpers import append_trailing, parse_bracket_items
from strategies import (
    COMMENT_STRATEGY,
    NAME_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    bracket_versions,
)


@given(
    name=NAME_STRATEGY,
    bracket_version=bracket_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_version_matching(
    name: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw, rendered = bracket_version
    spec = append_trailing(
        f"{name}{before_bracket}[version={rendered}]", spaces, comment
    )
    assert parse_bracket_items(spec) == {"version": raw}
