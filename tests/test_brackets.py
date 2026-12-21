from hypothesis import given, strategies as st

from helpers import parse_bracket_items, parse_package
from strategies import (
    PACKAGE_NAME_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    bracket_versions,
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
    assert parse_bracket_items(spec) == {"version": raw}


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
    assert parse_bracket_items(spec) == {"version": raw}
