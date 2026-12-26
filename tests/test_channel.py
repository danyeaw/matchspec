import pytest
from hypothesis import example, given, strategies as st
from parsimonious.exceptions import ParseError

from helpers import (
    parse_bracket_items,
    parse_build,
    parse_channel,
    parse_package,
    parse_subdir,
)
from strategies import (
    BUILD_GLOB_STRATEGY,
    BUILD_STRATEGY,
    CHANNEL_BASE_STRATEGY,
    CHANNEL_STRATEGY,
    KNOWN_SUBDIRS,
    KNOWN_SUBDIR_STRATEGY,
    LEADING_BOOLEAN_OPERATORS,
    NAMESPACE_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    SUBDIR_GLOB_STRATEGY,
    SUBDIR_STRATEGY,
    VERSION_STRATEGY,
    authority_channel_urls,
    bracket_channels,
    bracket_file_channels,
    channel_paths,
    file_channel_urls,
    file_url_channels,
    invalid_url_channel_paths,
    malformed_authority_url_channels,
    ported_channel_urls,
    url_channel_with_subdirs,
)


@pytest.mark.parametrize("subdir", KNOWN_SUBDIRS)
def test_positional_known_subdir_matching(subdir: str) -> None:
    spec = f"conda-forge/{subdir}::demo"
    assert parse_channel(spec) == f"conda-forge/{subdir}"
    assert parse_subdir(spec) == subdir


@given(
    channel=CHANNEL_BASE_STRATEGY,
    subdir=KNOWN_SUBDIR_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
def test_channel_known_subdir_matching(
    channel: str,
    subdir: str,
    name: str,
) -> None:
    spec = f"{channel}/{subdir}::{name}"
    assert parse_channel(spec) == f"{channel}/{subdir}"
    assert parse_subdir(spec) == subdir


def test_wildcard_channel_known_subdir_matching() -> None:
    spec = "*/linux-64::demo"
    assert parse_channel(spec) == "*/linux-64"
    assert parse_subdir(spec) == "linux-64"


def test_url_channel_known_subdir_matching() -> None:
    spec = "https://example.com/channel/linux-64::demo"
    assert parse_channel(spec) == "https://example.com/channel/linux-64"
    assert parse_subdir(spec) == "linux-64"


def test_url_channel_with_port_known_subdir_matching() -> None:
    spec = "https://example.com:8080/channel/linux-64::demo"
    assert parse_channel(spec) == "https://example.com:8080/channel/linux-64"
    assert parse_subdir(spec) == "linux-64"


def test_url_channel_with_ipv6_matching() -> None:
    spec = "https://[2001:db8::1]/channel::demo"
    assert parse_channel(spec) == "https://[2001:db8::1]/channel"
    assert parse_package(spec) == ("demo", None)
    assert parse_subdir(spec) is None


def test_url_channel_with_ipv6_port_subdir_matching() -> None:
    spec = "https://[::1]:8080/channel/linux-64::demo"
    assert parse_channel(spec) == "https://[::1]:8080/channel/linux-64"
    assert parse_subdir(spec) == "linux-64"


def test_url_channel_with_userinfo_matching() -> None:
    spec = "https://user:pass@example.com/channel::demo"
    assert parse_channel(spec) == "https://user:pass@example.com/channel"
    assert parse_package(spec) == ("demo", None)


@given(channel=malformed_authority_url_channels(), name=PACKAGE_NAME_STRATEGY)
def test_malformed_authority_url_channel_rejected(channel: str, name: str) -> None:
    with pytest.raises(ParseError):
        parse_channel(f"{channel}::{name}")


@given(channel=invalid_url_channel_paths(), name=PACKAGE_NAME_STRATEGY)
def test_non_file_url_channel_path_validation_retained(channel: str, name: str) -> None:
    with pytest.raises(ParseError):
        parse_channel(f"{channel}::{name}")


@given(
    scheme=st.sampled_from(["http", "https", "ftp", "s3", "HTTPS"]),
    path=channel_paths(),
    name=PACKAGE_NAME_STRATEGY,
)
def test_non_file_url_channel_empty_authority_rejected(
    scheme: str, path: str, name: str
) -> None:
    spec = f"{scheme}:///{path}::{name}"
    with pytest.raises(ParseError):
        parse_channel(spec)


@given(
    channel=authority_channel_urls(),
    name=PACKAGE_NAME_STRATEGY,
)
@example(channel="https://[::]/channel", name="demo")
@example(channel="https://example.com:/channel", name="demo")
@example(channel="https://[::ffff:192.0.2.1]/channel", name="demo")
@example(channel="https://user!$&'()*+,;=:pass@example.com/channel", name="demo")
@example(channel="https://[v7.a:b~c]/channel", name="demo")
@example(channel="https://ex%41mple.com/channel", name="demo")
def test_authority_url_channel_property_matching(channel: str, name: str) -> None:
    spec = f"{channel}::{name}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


def test_file_url_channel_matching() -> None:
    spec = "file:///srv/channel::demo"
    assert parse_channel(spec) == "file:///srv/channel"
    assert parse_package(spec) == ("demo", None)
    assert parse_subdir(spec) is None


def test_file_url_channel_known_subdir_matching() -> None:
    spec = "file:///srv/channel/linux-64::demo"
    assert parse_channel(spec) == "file:///srv/channel/linux-64"
    assert parse_package(spec) == ("demo", None)
    assert parse_subdir(spec) == "linux-64"


@given(channel=file_url_channels(), name=PACKAGE_NAME_STRATEGY)
@example(channel="file:///C:/My%20Channel", name="demo")
@example(channel="file:///Srv/Channel+1!x", name="demo")
def test_file_url_channel_path_matching(channel: str, name: str) -> None:
    spec = f"{channel}::{name}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_channel=bracket_file_channels(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_file_url_bracket_channel_matching(
    name: str,
    bracket_channel: tuple[str, str],
    before_bracket: str,
) -> None:
    raw, rendered = bracket_channel
    spec = f"{name}{before_bracket}[channel={rendered}]"
    assert parse_bracket_items(spec) == {"channel": raw}


@given(
    channel=file_channel_urls(),
    name=PACKAGE_NAME_STRATEGY,
)
def test_file_url_channel_property_matching(channel: str, name: str) -> None:
    spec = f"{channel}::{name}"
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)


def test_channel_known_subdir_with_namespace_matching() -> None:
    spec = "conda-forge/linux-64:ns:demo"
    assert parse_channel(spec) == "conda-forge/linux-64"
    assert parse_subdir(spec) == "linux-64"


def test_url_trailing_slash_not_subdir() -> None:
    spec = "https://example.com/channel/linux-64/::demo"
    assert parse_channel(spec) == "https://example.com/channel/linux-64/"
    assert parse_subdir(spec) is None


def test_known_subdir_prefix_is_not_split() -> None:
    spec = "conda-forge/linux-64-extra::demo"
    assert parse_channel(spec) == "conda-forge/linux-64-extra"
    assert parse_subdir(spec) is None


def test_plain_channel_non_subdir_continuation_is_channel_path() -> None:
    spec = "conda-forge/linux-64.extra::demo"
    assert parse_channel(spec) == "conda-forge/linux-64.extra"
    assert parse_subdir(spec) is None


def test_plain_channel_quoted_continuation_rejected() -> None:
    spec = 'conda-forge/linux-64"extra"::demo'
    with pytest.raises(ParseError):
        parse_channel(spec)


def test_unknown_trailing_channel_component_is_channel_path() -> None:
    spec = "conda-forge/label/dev::demo"
    assert parse_channel(spec) == "conda-forge/label/dev"
    assert parse_subdir(spec) is None


def test_label_channel_matching() -> None:
    for spec, expected in [
        ("conda-forge/label/Dev::demo", "conda-forge/label/Dev"),
        (
            "https://example.com/conda-forge/label/Dev::demo",
            "https://example.com/conda-forge/label/Dev",
        ),
    ]:
        assert parse_channel(spec) == expected
        assert parse_subdir(spec) is None


def test_channel_length_boundaries() -> None:
    component = "a" * 128
    assert parse_channel(f"{component}::demo") == component
    label = "L" * 128
    assert parse_channel(f"conda-forge/label/{label}::demo") == (
        f"conda-forge/label/{label}"
    )


def test_bracket_subdir_not_exposed_as_positional_subdir() -> None:
    spec = "demo[subdir=linux-64]"
    assert parse_subdir(spec) is None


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
    namespace=NAMESPACE_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
)
@example(namespace="ns", name="foo")
def test_channel_namespace_without_channel_matching(
    namespace: str,
    name: str,
) -> None:
    spec = f":{namespace}:{name}"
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
