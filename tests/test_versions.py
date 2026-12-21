from hypothesis import given, strategies as st

from helpers import parse_package
from strategies import (
    PACKAGE_NAME_STRATEGY,
    VERSION_LITERAL_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from(VERSION_PREFIXES),
    version=VERSION_STRATEGY,
)
def test_basic_version_matching(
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
    version=VERSION_LITERAL_STRATEGY,
)
def test_version_literal_matching(
    name: str,
    version: str,
) -> None:
    spec = f"{name} {version}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == version
