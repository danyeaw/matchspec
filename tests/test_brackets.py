from hypothesis import example, given, strategies as st

from helpers import parse_bracket_items, parse_package
from strategies import (
    PACKAGE_NAME_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    bracket_versions,
    python_escaped_property_values,
    structured_version_expressions,
    unquoted_angle_bracket_versions,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=bracket_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_version_matching(
    name: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
) -> None:
    raw, rendered = bracket_version
    spec = f"{name}{before_bracket}[version={rendered}]"
    assert parse_bracket_items(spec) == {"version": raw.replace(" ", "")}


@given(
    name=PACKAGE_NAME_STRATEGY,
    bracket_version=unquoted_angle_bracket_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_unquoted_angle_bracket_version_matching(
    name: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
) -> None:
    raw, rendered = bracket_version
    spec = f"{name}{before_bracket}[version={rendered}]"
    assert parse_bracket_items(spec) == {"version": raw.replace(" ", "")}


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from(VERSION_PREFIXES),
    version=VERSION_STRATEGY,
    bracket_version=bracket_versions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
def test_bracketed_version_with_direct_version_matching(
    name: str,
    prefix: str,
    version: str,
    bracket_version: tuple[str, str],
    before_bracket: str,
) -> None:
    raw, rendered = bracket_version
    spec = f"{name}{prefix}{version}{before_bracket}[version={rendered}]"
    assert parse_package(spec) == (
        name,
        version if prefix == " " else f"{prefix}{version}",
    )
    assert parse_bracket_items(spec) == {"version": raw.replace(" ", "")}


@given(
    name=PACKAGE_NAME_STRATEGY,
    expression=structured_version_expressions(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
@example(name="numpy", expression=">=1.21,<1.22", before_bracket="")
def test_bracketed_structured_version_matching(
    name: str,
    expression: str,
    before_bracket: str,
) -> None:
    spec = f"{name}{before_bracket}[version='{expression}']"
    assert parse_bracket_items(spec) == {"version": expression.replace(" ", "")}


@given(
    name=PACKAGE_NAME_STRATEGY,
    property_value=python_escaped_property_values(),
    before_bracket=st.text(alphabet=" \t\r\n", max_size=4),
)
@example(
    name="pkg",
    property_value=("a\nb", '"a\\nb"'),
    before_bracket=" ",
)
@example(
    name="pkg",
    property_value=("\tA", '"\\t\\x41"'),
    before_bracket="",
)
def test_python_escape_bracket_value_decoding(
    name: str,
    property_value: tuple[str, str],
    before_bracket: str,
) -> None:
    expected, rendered = property_value
    spec = f"{name}{before_bracket}[license={rendered}]"
    assert parse_bracket_items(spec) == {"license": expected}
