from hypothesis import given, strategies as st

from helpers import parse_bracket_items, parse_build, parse_package
from strategies import (
    BUILD_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    boolean_versions,
    bracket_boolean_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(),
)
def test_boolean_version_matching(
    name: str,
    version: str,
) -> None:
    spec = f"{name} {version}"
    assert parse_package(spec) == (name, version.replace(" ", ""))


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(spaced=True),
)
def test_boolean_version_whitespace_matching(
    name: str,
    version: str,
) -> None:
    spec = f"{name} {version}"
    assert parse_package(spec) == (name, version.replace(" ", ""))


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(),
    build=BUILD_STRATEGY,
    separator=st.sampled_from([" "]),
)
def test_boolean_version_with_build_matching(
    name: str,
    version: str,
    build: str,
    separator: str,
) -> None:
    spec = f"{name} {version}{separator}{build}"
    assert parse_package(spec) == (name, version.replace(" ", ""))
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_boolean_version_matching(
    name: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = f"{name}{before_bracket}[version={rendered_version}]"
    assert parse_bracket_items(spec) == {"version": raw_version.replace(" ", "")}


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_boolean_version_with_build_number_matching(
    name: str,
    bracket_version: tuple[str, str],
    separator: str,
    before_bracket: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = (
        f"{name}{before_bracket}[version={rendered_version}"
        f"{separator}build_number=0]"
    )
    assert parse_bracket_items(spec) == {
        "version": raw_version.replace(" ", ""),
        "build_number": "0",
    }


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    build=BUILD_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_boolean_version_with_build_matching(
    name: str,
    bracket_version: tuple[str, str],
    build: str,
    separator: str,
    before_bracket: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = (
        f"{name}{before_bracket}[version={rendered_version}"
        f"{separator}build={build}]"
    )
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {
        "version": raw_version.replace(" ", ""),
        "build": build,
    }
