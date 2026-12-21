from hypothesis import example, given, strategies as st

from helpers import (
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
    LEADING_BOOLEAN_OPERATORS,
    NAMESPACE_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    SUBDIR_GLOB_STRATEGY,
    SUBDIR_STRATEGY,
    VERSION_STRATEGY,
    bracket_channels,
    ported_channel_urls,
    url_channel_with_subdirs,
)


@given(channel=CHANNEL_STRATEGY)
def test_channel_wildcard_matching(channel: str) -> None:
    spec = f"{channel}::*"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == ("*", None)


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
def test_channel_package_matching(
    channel: str,
    name: str,
) -> None:
    spec = f"{channel}::{name}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
)
def test_channel_version_matching(
    channel: str,
    name: str,
    operator: str,
    version: str,
) -> None:
    spec = f"{channel}::{name} {operator}{version}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"{operator}{version}")


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
)
def test_channel_version_build_matching(
    channel: str,
    name: str,
    operator: str,
    version: str,
    build: str,
) -> None:
    spec = f"{channel}::{name} {operator}{version} {build}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    channel=CHANNEL_STRATEGY,
)
def test_equals_bracketed_channel_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
) -> None:
    spec = f"{name}={version}={build}[channel={channel}]"
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
    channel=CHANNEL_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_spaced_bracketed_channel_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
    before_bracket: str,
) -> None:
    spec = f"{name} {version} {build}{before_bracket}[channel={channel}]"
    assert parse_package(spec) == (name, version)
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    name=PACKAGE_NAME_STRATEGY,
    channel=CHANNEL_STRATEGY,
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_channel_matching(
    name: str,
    channel: str,
    before_bracket: str,
) -> None:
    spec = f"{name}{before_bracket}[channel={channel}]"
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    channel=CHANNEL_BASE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
def test_channel_wildcard_subdir_matching(
    channel: str,
    name: str,
) -> None:
    spec = f"{channel}/*::{name}"
    assert parse_channel(spec) == f"{channel}/*"
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
def test_channel_subdir_matching(
    channel: str,
    subdir: str,
    name: str,
) -> None:
    spec = f"{channel}/{subdir}::{name}"
    assert parse_channel(spec) == f"{channel}/{subdir}"
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_GLOB_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=st.one_of(BUILD_STRATEGY, BUILD_GLOB_STRATEGY),
)
def test_channel_subdir_version_build_matching(
    channel: str,
    subdir: str,
    name: str,
    operator: str,
    version: str,
    build: str,
) -> None:
    spec = f"{channel}/{subdir}::{name} {operator}{version} {build}"
    assert parse_channel(spec) == f"{channel}/{subdir}"
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    channel=CHANNEL_STRATEGY,
    subdir=SUBDIR_GLOB_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_channel_subdir_matching(
    name: str,
    channel: str,
    subdir: str,
    separator: str,
    before_bracket: str,
) -> None:
    spec = f"{name}{before_bracket}[channel={channel}{separator}subdir={subdir}]"
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel, "subdir": subdir}


@given(
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
    channel=CHANNEL_BASE_STRATEGY,
    subdir=SUBDIR_STRATEGY,
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_equals_bracketed_channel_subdir_matching(
    name: str,
    version: str,
    build: str,
    channel: str,
    subdir: str,
    separator: str,
    before_bracket: str,
) -> None:
    spec = (
        f"{name}={version}={build}{before_bracket}"
        f"[channel={channel}{separator}subdir={subdir}]"
    )
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": channel, "subdir": subdir}


@given(
    name=PACKAGE_NAME_STRATEGY,
    channel=url_channel_with_subdirs(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_url_channel_subdir_matching(
    name: str,
    channel: str,
    before_bracket: str,
) -> None:
    spec = f"{name}{before_bracket}[channel={channel}]"
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {"channel": channel}


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
    bracket_channel=bracket_channels(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_channel_equals_version_build_bracketed_channel_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
    bracket_channel: tuple[str, str],
    before_bracket: str,
) -> None:
    bracket_raw, bracket_rendered = bracket_channel
    spec = (
        f"{channel}::{name}={version}={build}{before_bracket}"
        f"[channel={bracket_rendered}]"
    )
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {"channel": bracket_raw}


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=st.one_of(st.none(), SUBDIR_GLOB_STRATEGY),
    namespace=NAMESPACE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
@example(channel="conda-forge", subdir=None, namespace="ns", name="foo")
@example(channel="conda-forge", subdir="linux-64", namespace="ns", name="foo")
def test_channel_namespace_matching(
    channel: str,
    subdir: str | None,
    namespace: str,
    name: str,
) -> None:
    channel_part = channel if subdir is None else f"{channel}/{subdir}"
    spec = f"{channel_part}:{namespace}:{name}"
    assert parse_channel(spec) == channel_part
    assert parse_package(spec) == (name, None)


@given(
    use_namespace=st.booleans(),
    namespace=NAMESPACE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
@example(use_namespace=False, namespace="ns", name="foo")
@example(use_namespace=True, namespace="ns", name="foo")
def test_channel_namespace_without_channel_matching(
    use_namespace: bool,
    namespace: str,
    name: str,
) -> None:
    spec = f":{namespace}:{name}" if use_namespace else f"::{name}"
    assert parse_channel(spec) is None
    assert parse_package(spec) == (name, None)


@given(
    channel=ported_channel_urls(),
    namespace=NAMESPACE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    use_namespace=st.booleans(),
)
@example(
    channel="https://host.example.com/linux-64",
    namespace="ns",
    name="foo",
    use_namespace=True,
)
@example(
    channel="https://host.example.com:8080/linux-64",
    namespace="ns",
    name="foo",
    use_namespace=False,
)
def test_url_channel_namespace_matching(
    channel: str,
    namespace: str,
    name: str,
    use_namespace: bool,
) -> None:
    separator = f":{namespace}:" if use_namespace else "::"
    spec = f"{channel}{separator}{name}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=st.one_of(st.none(), SUBDIR_STRATEGY),
    namespace=NAMESPACE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(LEADING_BOOLEAN_OPERATORS),
    version=VERSION_STRATEGY,
    build=BUILD_GLOB_STRATEGY,
)
@example(
    channel="conda-forge",
    subdir="linux-64",
    namespace="ns",
    name="foo",
    operator=">=",
    version="1.0",
    build="py39_0",
)
def test_channel_namespace_version_build_matching(
    channel: str,
    subdir: str | None,
    namespace: str,
    name: str,
    operator: str,
    version: str,
    build: str,
) -> None:
    channel_part = channel if subdir is None else f"{channel}/{subdir}"
    spec = f"{channel_part}:{namespace}:{name} {operator}{version} {build}"
    assert parse_channel(spec) == channel_part
    assert parse_package(spec) == (name, f"{operator}{version}")
    assert parse_build(spec) == build
