import pytest
from hypothesis import given, strategies as st
from parsimonious.exceptions import ParseError

from helpers import (
    parse_bracket_items,
    parse_build,
    parse_channel,
    parse_matchspec,
    parse_package,
)
from strategies import (
    BUILD_GLOB_STRATEGY,
    BUILD_STRATEGY,
    CHANNEL_STRATEGY,
    GLOB_FORBIDDEN_OPERATORS,
    PACKAGE_NAME_STRATEGY,
    QUOTE_CHARS,
    SPACED_OPERATORS,
    VERSION_GLOB_STRATEGY,
    VERSION_LITERAL_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    boolean_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from(
        [prefix for prefix in VERSION_PREFIXES if prefix not in GLOB_FORBIDDEN_OPERATORS]
    ),
    version=VERSION_GLOB_STRATEGY,
)
def test_glob_version_matching(
    name: str,
    prefix: str,
    version: str,
) -> None:
    spec = f"{name}{prefix}{version}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if prefix == " " else f"{prefix}{version}")


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_GLOB_STRATEGY,
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
    separator=st.sampled_from([" ", "="]),
)
def test_glob_version_build_matching(
    name: str,
    version: str,
    build: str,
    separator: str,
) -> None:
    spec = f"{name}{separator}{version}{separator}{build}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if separator == " " else f"={version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(
        [operator for operator in SPACED_OPERATORS if operator not in GLOB_FORBIDDEN_OPERATORS]
    ),
    version=VERSION_GLOB_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
)
def test_operator_version_build_glob_matching(
    name: str,
    operator: str,
    version: str,
    build: str,
) -> None:
    spec = f"{name} {operator}{version} {build}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == f"{operator}{version}"
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY),
    build=BUILD_GLOB_STRATEGY,
)
def test_spaced_build_glob_matching(
    name: str,
    version: str,
    build: str,
) -> None:
    spec = f"{name} {version} {build}"
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    before_bracket: str,
) -> None:
    spec = f"{name} {version}{before_bracket}[build={build}]"
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"build": build}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_quoted_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    quote: str,
    before_bracket: str,
) -> None:
    spec = f"{name} {version}{before_bracket}[build={quote}{build}{quote}]"
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"build": build}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_quoted_equals_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    quote: str,
    before_bracket: str,
) -> None:
    expected = f"={build}"
    spec = f"{name} {version}{before_bracket}[build={quote}{expected}{quote}]"
    assert parse_build(spec) == expected
    assert parse_bracket_items(spec) == {"build": expected}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
)
def test_boolean_version_glob_matching(
    name: str,
    version: str,
) -> None:
    spec = f"{name} {version}"
    assert parse_package(spec) == (name, version)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
    build=BUILD_GLOB_STRATEGY,
    separator=st.sampled_from([" "]),
)
def test_boolean_version_glob_with_build_matching(
    name: str,
    version: str,
    build: str,
    separator: str,
) -> None:
    spec = f"{name} {version}{separator}{build}"
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY),
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
)
def test_channel_equals_version_build_glob_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
) -> None:
    spec = f"{channel}::{name}={version}={build}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
    build=BUILD_GLOB_STRATEGY,
)
def test_channel_boolean_version_glob_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
) -> None:
    spec = f"{channel}::{name} {version} {build}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build


@given(
    spec=st.sampled_from(
        ["**", "**foo", "foo**", "foo*bar", "foo**bar", "**foo**", "*-**", "pkg*"]
    )
)
def test_double_star_and_internal_star_name_matching(spec: str) -> None:
    assert parse_package(spec) == (spec, None)


def test_double_star_version_and_build_matching() -> None:
    assert parse_package("pkg 1.0.**") == ("pkg", "1.0.**")
    assert parse_package("pkg=1.0.**") == ("pkg", "=1.0.**")
    assert parse_build("pkg 1.0 py**") == "py**"
    assert parse_build("pkg=1.0=py**") == "py**"
    assert parse_bracket_items("pkg[version='1.0.**']") == {"version": "1.0.**"}
    assert parse_bracket_items("pkg[build=py**]") == {"build": "py**"}


def test_double_star_and_internal_star_channel_matching() -> None:
    assert parse_channel("conda-**::pkg") == "conda-**"
    assert parse_channel("conda*forge::pkg") == "conda*forge"
    assert parse_package("**::pkg") == ("pkg", None)


def test_globbed_build_allowed_in_matchspec_but_not_artifact() -> None:
    assert parse_build("pkg=1.0=py**") == "py**"
    with pytest.raises(ParseError):
        parse_matchspec("relpath/pkg-1.0-py**.conda")

