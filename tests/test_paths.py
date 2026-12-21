from hypothesis import given, strategies as st

from helpers import append_trailing, parse_bracket_items, parse_path, parse_url
from strategies import (
    COMMENT_STRATEGY,
    QUOTE_CHARS,
    TRAILING_SPACES_STRATEGY,
    package_filenames,
    package_paths,
)


@given(
    path=package_paths(),
    leading=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_package_path_matching(
    path: str,
    leading: str,
    spaces: str,
    comment: str,
) -> None:
    spec = f"{leading}{append_trailing(path, spaces, comment)}"
    assert parse_path(spec) == path
    if path.startswith("file:///"):
        assert parse_url(spec) == path


@given(
    path=package_paths().filter(lambda value: "\\" not in value),
    key=st.sampled_from(["url", "fn"]),
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_quoted_bracketed_path_matching(
    path: str,
    key: str,
    quote: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"*{before_bracket}[{key}={quote}{path}{quote}]",
        spaces,
        comment,
    )
    assert parse_bracket_items(spec) == {key: path}


@given(
    filename=package_filenames(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_unquoted_bracketed_filename_matching(
    filename: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"*{before_bracket}[fn={filename}]", spaces, comment)
    assert parse_bracket_items(spec) == {"fn": filename}
