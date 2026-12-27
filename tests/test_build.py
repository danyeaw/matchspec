import pytest
from hypothesis import given, strategies as st

from helpers import parse_bracket_items, parse_build, parse_package
from strategies import (
    BUILD_PATTERN_STRATEGY,
    BUILD_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    bracket_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from([prefix for prefix in VERSION_PREFIXES if prefix != "="]),
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
)
def test_spaced_build_matching(
    name: str,
    prefix: str,
    version: str,
    build: str,
) -> None:
    spec = f"{name}{prefix}{version} {build}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if prefix == " " else f"{prefix}{version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from([prefix for prefix in VERSION_PREFIXES if prefix != " "]),
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
)
def test_equals_separated_build_matching(
    name: str,
    prefix: str,
    version: str,
    build: str,
) -> None:
    spec = f"{name}{prefix}{version}={build}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if prefix == " " else f"{prefix}{version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_versions(),
    build=BUILD_PATTERN_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_build_matching(
    name: str,
    bracket_version: tuple[str, str],
    build: str,
    separator: str,
    before_bracket: str,
) -> None:
    raw_version, rendered_version = bracket_version
    spec = (
        f"{name}{before_bracket}[version={rendered_version}{separator}build={build}]"
    )
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {
        "version": raw_version.replace(" ", ""),
        "build": build,
    }
