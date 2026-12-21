from hypothesis import given, strategies as st

from helpers import (
    append_trailing,
    parse_bracket_items,
    parse_build,
    parse_channel,
    parse_legacy_track_feature,
    parse_name,
    parse_package,
)
from strategies import (
    BUILD_STRATEGY,
    CHANNEL_STRATEGY,
    COMMENT_STRATEGY,
    NAME_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    PROPERTY_KEY_STRATEGY,
    TRAILING_SPACES_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    bracket_boolean_versions,
    bracket_build_numbers,
    bracket_builds,
    bracket_channels,
    bracket_properties,
    bracket_property_values,
    checksum_properties,
    feature_property_values,
    license_property_values,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    property_key=PROPERTY_KEY_STRATEGY,
    property_value=bracket_property_values(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracket_property_matching(
    name: str,
    property_key: str,
    property_value: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_value, rendered_value = property_value
    spec = append_trailing(
        f"{name}{before_bracket}[{property_key}={rendered_value}]",
        spaces,
        comment,
    )
    assert parse_name(spec) == name
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {property_key: raw_value}


@given(
    name=PACKAGE_NAME_STRATEGY,
    properties=bracket_properties(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_multiple_bracket_properties_matching(
    name: str,
    properties: list[tuple[str, str, str]],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    rendered = separator.join(
        f"{key}={rendered_value}" for key, _, rendered_value in properties
    )
    spec = append_trailing(f"{name}{before_bracket}[{rendered}]", spaces, comment)
    assert parse_name(spec) == name
    assert parse_bracket_items(spec) == {
        key: raw_value for key, raw_value, _ in properties
    }


@given(
    name=PACKAGE_NAME_STRATEGY,
    property_key=st.sampled_from(["features", "track_features"]),
    feature_value=feature_property_values(),
    bracket_build=bracket_builds(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_feature_property_with_build_matching(
    name: str,
    property_key: str,
    feature_value: tuple[str, str],
    bracket_build: tuple[str, str],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_feature, rendered_feature = feature_value
    raw_build, rendered_build = bracket_build
    spec = append_trailing(
        f"{name}{before_bracket}[{property_key}={rendered_feature}"
        f"{separator}build={rendered_build}]",
        spaces,
        comment,
    )
    assert parse_build(spec) == raw_build
    assert parse_bracket_items(spec) == {
        property_key: raw_feature,
        "build": raw_build,
    }


@given(
    name=PACKAGE_NAME_STRATEGY,
    property_key=st.sampled_from(["license", "license_family"]),
    property_value=license_property_values(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_license_property_matching(
    name: str,
    property_key: str,
    property_value: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_value, rendered_value = property_value
    spec = append_trailing(
        f"{name}{before_bracket}[{property_key}={rendered_value}]",
        spaces,
        comment,
    )
    assert parse_bracket_items(spec) == {property_key: raw_value}


@given(
    name=PACKAGE_NAME_STRATEGY,
    checksum=checksum_properties(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_checksum_property_matching(
    name: str,
    checksum: tuple[str, str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    key, raw_value, rendered_value = checksum
    spec = append_trailing(
        f"{name}{before_bracket}[{key}={rendered_value}]",
        spaces,
        comment,
    )
    assert parse_name(spec) == name
    assert parse_bracket_items(spec) == {key: raw_value}


@given(
    name=NAME_STRATEGY,
    prefix=st.sampled_from(VERSION_PREFIXES),
    version=VERSION_STRATEGY,
    bracket_build=bracket_builds(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracketed_build_with_version_matching(
    name: str,
    prefix: str,
    version: str,
    bracket_build: tuple[str, str],
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_build, rendered_build = bracket_build
    spec = append_trailing(
        f"{name}{prefix}{version}{before_bracket}[build={rendered_build}]",
        spaces,
        comment,
    )
    assert parse_package(spec) == (
        name,
        version if prefix == " " else f"{prefix}{version}",
    )
    assert parse_build(spec) == raw_build
    assert parse_bracket_items(spec) == {"build": raw_build}


@given(
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(["!=", "~=", "<", ">", "<=", ">="]),
    version=VERSION_STRATEGY,
    bracket_build_number=bracket_build_numbers(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_bracket_operator_version_with_build_number_matching(
    name: str,
    operator: str,
    version: str,
    bracket_build_number: tuple[str, str],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_build_number, rendered_build_number = bracket_build_number
    spec = append_trailing(
        f"{name}{before_bracket}[version{operator}{version}"
        f"{separator}build_number={rendered_build_number}]",
        spaces,
        comment,
    )
    assert parse_package(spec) == (name, None)
    assert parse_bracket_items(spec) == {
        "version": f"{operator}{version}",
        "build_number": raw_build_number,
    }


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_boolean_versions(),
    bracket_build=bracket_builds(),
    bracket_build_number=bracket_build_numbers(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_bracket_properties_matching(
    channel: str,
    name: str,
    bracket_version: tuple[str, str],
    bracket_build: tuple[str, str],
    bracket_build_number: tuple[str, str],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_version, rendered_version = bracket_version
    raw_build, rendered_build = bracket_build
    raw_build_number, rendered_build_number = bracket_build_number
    spec = append_trailing(
        f"{channel}::{name}{before_bracket}"
        f"[version={rendered_version}{separator}build={rendered_build}"
        f"{separator}build_number={rendered_build_number}]",
        spaces,
        comment,
    )
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, None)
    assert parse_build(spec) == raw_build
    assert parse_bracket_items(spec) == {
        "version": raw_version,
        "build": raw_build,
        "build_number": raw_build_number,
    }


@given(
    name=NAME_STRATEGY,
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_legacy_track_feature_matching(
    name: str,
    spaces: str,
    comment: str,
) -> None:
    spec = append_trailing(f"{name}@", spaces, comment)
    assert parse_legacy_track_feature(spec) == name
    assert parse_name(spec) == name
    assert parse_package(spec) == (name, None)


@given(
    channel=CHANNEL_STRATEGY,
    name=PACKAGE_NAME_STRATEGY,
    version=VERSION_STRATEGY,
    build=BUILD_STRATEGY,
    bracket_name=bracket_property_values(),
    bracket_channel=bracket_channels(),
    bracket_version=bracket_boolean_versions(),
    bracket_build=bracket_builds(),
    separator=st.sampled_from([" ", ",", " , ", "\t", "  "]),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=COMMENT_STRATEGY,
)
def test_channel_conflicting_bracket_properties_matching(
    channel: str,
    name: str,
    version: str,
    build: str,
    bracket_name: tuple[str, str],
    bracket_channel: tuple[str, str],
    bracket_version: tuple[str, str],
    bracket_build: tuple[str, str],
    separator: str,
    before_bracket: str,
    spaces: str,
    comment: str,
) -> None:
    raw_name, rendered_name = bracket_name
    raw_channel, rendered_channel = bracket_channel
    raw_version, rendered_version = bracket_version
    raw_build, rendered_build = bracket_build
    spec = append_trailing(
        f"{channel}::{name}={version}={build}{before_bracket}"
        f"[name={rendered_name}{separator}channel={rendered_channel}"
        f"{separator}version={rendered_version}{separator}build={rendered_build}]",
        spaces,
        comment,
    )
    assert parse_channel(spec) == channel
    assert parse_package(spec) == (name, f"={version}")
    assert parse_build(spec) == build
    assert parse_bracket_items(spec) == {
        "name": raw_name,
        "channel": raw_channel,
        "version": raw_version,
        "build": raw_build,
    }
