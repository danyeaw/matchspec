from hypothesis import given, strategies as st

from helpers import append_trailing, parse_bracket_items, parse_build, parse_package
from strategies import (
    BUILD_STRATEGY,
    COMMENT_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    boolean_versions,
    bracket_boolean_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_boolean_version_matching(
    name: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {version}", spaces, comment)
    assert parse_package(spec) == (name, version)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(spaced=True),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_boolean_version_whitespace_matching(
    name: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {version}", spaces, comment)
    assert parse_package(spec) == (name, version)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(),
    build=BUILD_STRATEGY,
    separator=st.sampled_from([" ", "="]),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_boolean_version_with_build_matching(
    name: str,
    version: str,
    build: str,
    separator: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {version}{separator}{build}", spaces, comment)
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_boolean_version_matching(
    name: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = append_trailing(
        f"{name}{before_bracket}[version={rendered_version}]", spaces, comment
    )
    assert parse_bracket_items(spec) == {"version": raw_version}


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_boolean_version_with_build_number_matching(
    name: str,
    bracket_version: tuple[str, str],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = append_trailing(
        f"{name}{before_bracket}[version={rendered_version}"
        f"{separator}build_number=0]",
        spaces,
        comment,
    )
    assert parse_bracket_items(spec) == {
        "version": raw_version,
        "build_number": "0",
    }


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    build=BUILD_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_boolean_version_with_build_matching(
    name: str,
    bracket_version: tuple[str, str],
    build: str,
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = append_trailing(
        f"{name}{before_bracket}[version={rendered_version}"
        f"{separator}build={build}]",
        spaces,
        comment,
    )
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"version": raw_version, "build": build}
