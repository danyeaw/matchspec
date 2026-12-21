from hypothesis import given, strategies as st

from helpers import append_trailing, parse_bracket_items, parse_build, parse_channel, parse_package
from strategies import (
    BUILD_GLOB_STRATEGY,
    CHANNEL_STRATEGY,
    COMMENT_STRATEGY,
    LEADING_BOOLEAN_OPERATORS,
    NAME_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    SUBDIR_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    bracket_subdirs,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_subdir=bracket_subdirs(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_subdir_matching(
    name: str,
    bracket_subdir: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw, rendered = bracket_subdir
    spec = append_trailing(
        f"{name}{before_bracket}[subdir={rendered}]", spaces, comment
    )
    assert parse_bracket_items(spec) == {"subdir": raw}


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    bracket_subdir=bracket_subdirs(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_prefix_with_bracketed_subdir_matching(
    channel: str,
    name: str,
    bracket_subdir: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw, rendered = bracket_subdir
    spec = append_trailing(
        f"{channel}::{name}{before_bracket}[subdir={rendered}]",
        spaces,
        comment,
    )
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"subdir": raw}


@given(
    subdir=SUBDIR_STRATEGY,
    name=NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_subdir_matching(
    subdir: str,
    name: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"*/{subdir}::{name}", spaces, comment)
    assert parse_channel(spec) == f"*/{subdir}"
    assert parse_package(spec) == (name, None)


@given(
    subdir=SUBDIR_STRATEGY,
    name=NAME_STRATEGY,
    prefix=st.sampled_from(VERSION_PREFIXES),
    version=VERSION_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_subdir_version_matching(
    subdir: str,
    name: str,
    prefix: str,
    version: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"*/{subdir}::{name}{prefix}{version}", spaces, comment)
    assert parse_channel(spec) == f"*/{subdir}"
    assert parse_package(spec) == (name, version if prefix == " " else f"{prefix}{version}")


@given(
    subdir=SUBDIR_STRATEGY,
    name=NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_subdir_version_build_matching(
    subdir: str,
    name: str,
    operator: str,
    version: str,
    build: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(
        f"*/{subdir}::{name} {operator}{version} {build}", spaces, comment
    )
    assert parse_channel(spec) == f"*/{subdir}"
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build
