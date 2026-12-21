from hypothesis import given, strategies as st

from helpers import (
    append_trailing,
    parse_bracket_items,
    parse_build,
    parse_channel,
    parse_package,
)
from strategies import (
    BUILD_GLOB_STRATEGY,
    BUILD_STRATEGY,
    CHANNEL_STRATEGY,
    COMMENT_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    QUOTE_CHARS,
    SPACED_OPERATORS,
    TRAILING_SPACES_STRATEGY,
    VERSION_GLOB_STRATEGY,
    VERSION_LITERAL_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    boolean_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from(VERSION_PREFIXES),
    version=VERSION_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_glob_version_matching(
    name: str,
    prefix: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name}{prefix}{version}", spaces, comment)
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if prefix == " " else f"{prefix}{version}")


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_GLOB_STRATEGY,
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
    separator=st.sampled_from([" ", "="]),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_glob_version_build_matching(
    name: str,
    version: str,
    build: str,
    separator: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}{separator}{version}{separator}{build}", spaces, comment
    )
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == (version if separator == " " else f"={version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(SPACED_OPERATORS),
    version=VERSION_GLOB_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_operator_version_build_glob_matching(
    name: str,
    operator: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {operator}{version}={build}", spaces, comment)
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == f"{operator}{version}"
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY),
    build=BUILD_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_spaced_build_glob_matching(
    name: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {version} {build}", spaces, comment)
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name} {version}{before_bracket}[build={build}]", spaces, comment
    )
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"build": build}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_quoted_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    quote: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name} {version}{before_bracket}[build={quote}{build}{quote}]",
        spaces,
        comment,
    )
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"build": build}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_LITERAL_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    quote=st.sampled_from(QUOTE_CHARS),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_quoted_equals_bracketed_build_glob_matching(
    name: str,
    version: str,
    build: str,
    quote: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    expected = f"={build}"
    spec = append_trailing(
        f"{name} {version}{before_bracket}[build={quote}{expected}{quote}]",
        spaces,
        comment,
    )
    assert parse_build(spec) == expected
    assert parse_bracket_items(spec) == {"build": expected}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_boolean_version_glob_matching(
    name: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name} {version}", spaces, comment)
    assert parse_package(spec) == (name, version)


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
    build=BUILD_GLOB_STRATEGY,
    separator=st.sampled_from([" ", "="]),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_boolean_version_glob_with_build_matching(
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
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=st.one_of(VERSION_STRATEGY, VERSION_GLOB_STRATEGY),
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_equals_version_build_glob_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}::{name}={version}={build}", spaces, comment)
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=boolean_versions(glob=True, equals_everywhere=True),
    build=BUILD_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_boolean_version_glob_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}::{name} {version} {build}", spaces, comment)
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build
