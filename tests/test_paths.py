from hypothesis import given, strategies as st

from helpers import parse_bracket_items, parse_path, parse_url
from strategies import (
    QUOTE_CHARS,
    package_filenames,
    package_paths,
)


@given(path=package_paths())
def test_package_path_matching(path: str) -> None:
    assert parse_path(path) == path
    if path.startswith("file:///"):
        assert parse_url(path) == path


@given(
    path=package_paths().filter(lambda value: "\\" not in value),
    key=st.sampled_from(["url", "fn"]),
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_quoted_bracketed_path_matching(
    path: str,
    key: str,
    quote: str,
    before_bracket: str,
) -> None:
    spec = f"*{before_bracket}[{key}={quote}{path}{quote}]"
    assert parse_bracket_items(spec) == {key: path}


@given(
    filename=package_filenames(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_unquoted_bracketed_filename_matching(
    filename: str,
    before_bracket: str,
) -> None:
    spec = f"*{before_bracket}[fn={filename}]"
    assert parse_bracket_items(spec) == {"fn": filename}
