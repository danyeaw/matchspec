from hypothesis import given, strategies as st

from helpers import append_trailing, parse_package
from strategies import (
    COMMENT_STRATEGY,
    NAME_STRATEGY,
    SPACED_OPERATORS,
    TRAILING_SPACES_STRATEGY,
    VERSION_STRATEGY,
)


@given(
    name=NAME_STRATEGY,
    operator=st.sampled_from(SPACED_OPERATORS),
    version=VERSION_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_version_operator_whitespace_matching(
    name: str,
    operator: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {operator} {version}", spaces, comment)
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == f"{operator} {version}"
