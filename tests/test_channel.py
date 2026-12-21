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
    CHANNEL_BASE_STRATEGY,
    CHANNEL_STRATEGY,
    COMMENT_STRATEGY,
    LEADING_BOOLEAN_OPERATORS,
    NAME_STRATEGY,
    SUBDIR_GLOB_STRATEGY,
    SUBDIR_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    VERSION_STRATEGY,
    url_channel_with_subdirs,
)


@given(
    channel=CHANNEL_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_wildcard_matching(
    channel: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}::*", spaces, comment)
    assert parse_channel(spec) == channel
    assert parse_package(spec) == ("*", None)


@given(
    channel=CHANNEL_STRATEGY,
    name=NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_package_matching(
    channel: str,
    name: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}::{name}", spaces, comment)
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_STRATEGY,
    name=NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_version_matching(
    channel: str,
    name: str,
    operator: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}::{name} {operator}{version}", spaces, comment)
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"{operator}{version}")


@given(
    channel=CHANNEL_STRATEGY,
    name=NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_version_build_matching(
    channel: str,
    name: str,
    operator: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{channel}::{name} {operator}{version} {build}", spaces, comment
    )
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build


@given(
    name=NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    channel=CHANNEL_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_equals_bracketed_channel_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}={version}={build}[channel={channel}]", spaces, comment
    )
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    name=NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
    channel=CHANNEL_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_spaced_bracketed_channel_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name} {version} {build}{before_bracket}[channel={channel}]",
        spaces,
        comment,
    )
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    name=NAME_STRATEGY,
    channel=CHANNEL_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_channel_matching(
    name: str,
    channel: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}{before_bracket}[channel={channel}]", spaces, comment
    )
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    channel=CHANNEL_BASE_STRATEGY,
    name=NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_wildcard_subdir_matching(
    channel: str,
    name: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}/*::{name}", spaces, comment)
    assert parse_channel(spec) == f"{channel}/*"
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_STRATEGY,
    name=NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_subdir_matching(
    channel: str,
    subdir: str,
    name: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{channel}/{subdir}::{name}", spaces, comment)
    assert parse_channel(spec) == f"{channel}/{subdir}"
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_GLOB_STRATEGY,
    name=NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_subdir_version_build_matching(
    channel: str,
    subdir: str,
    name: str,
    operator: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{channel}/{subdir}::{name} {operator}{version} {build}", spaces, comment
    )
    assert parse_channel(spec) == f"{channel}/{subdir}"
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build


@given(
    name=NAME_STRATEGY,
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_GLOB_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_channel_subdir_matching(
    name: str,
    channel: str,
    subdir: str,
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}{before_bracket}[channel={channel}{separator}subdir={subdir}]",
        spaces,
        comment,
    )
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel, "subdir": subdir}


@given(
    name=NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_equals_bracketed_channel_subdir_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
    subdir: str,
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}={version}={build}{before_bracket}"
        f"[channel={channel}{separator}subdir={subdir}]",
        spaces,
        comment,
    )
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel, "subdir": subdir}


@given(
    name=NAME_STRATEGY,
    channel=url_channel_with_subdirs(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_url_channel_subdir_matching(
    name: str,
    channel: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"{name}{before_bracket}[channel={channel}]", spaces, comment
    )
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel}
