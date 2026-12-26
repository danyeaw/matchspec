from hypothesis import example, given, strategies as st

from helpers import parse_build, parse_package
from strategies import (
    BUILD_GLOB_STRATEGY,
    MAX_VERSION_LENGTH,
    PACKAGE_NAME_STRATEGY,
    VERSION_LITERAL_STRATEGY,
    VERSION_PREFIXES,
    VERSION_STRATEGY,
    structured_version_expressions,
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


@given(
    name=PACKAGE_NAME_STRATEGY,
    expression=structured_version_expressions(),
)
@example(name="pkg", expression="a|b,c")
@example(name="pkg", expression="(a|b),c")
@example(name="pkg", expression="=((a|b),c)")
@example(name="pkg", expression=r"^(1|2),(3|4)$")
@example(name="pkg", expression=r"^1\.2\.3$")
@example(name="pkg", expression=r"^(?:a|b)$")
@example(name="pkg", expression=r"^(?P<group>a)$")
@example(name="pkg", expression="1!2.3.4+local_1")
def test_structured_version_expressions(
    name: str, expression: str
) -> None:
    spec = f"{name} {expression}"
    assert parse_package(spec) == (name, expression)


@given(
    name=PACKAGE_NAME_STRATEGY,
    expression=structured_version_expressions(),
    build=BUILD_GLOB_STRATEGY,
    separator=st.sampled_from([" "]),
)
@example(
    name="numpy",
    expression=">=1.21.0",
    build="py39h1234567_0",
    separator=" ",
)
def test_structured_version_expression_with_build_matching(
    name: str,
    expression: str,
    build: str,
    separator: str,
) -> None:
    spec = f"{name} {expression}{separator}{build}"
    assert parse_package(spec) == (name, expression)
    assert parse_build(spec) == build


@given(
    name=PACKAGE_NAME_STRATEGY,
    prefix=st.sampled_from(["<", "<=", ">", ">="]),
    version=VERSION_LITERAL_STRATEGY.filter(
        lambda value: len(value) < MAX_VERSION_LENGTH
    ),
)
@example(name="pkg", prefix=">=", version="1.0")
@example(name="pkg", prefix="<", version="2")
def test_operator_with_glob_version_matching(
    name: str,
    prefix: str,
    version: str,
) -> None:
    spec = f"{name}{prefix}{version}*"
    assert parse_package(spec) == (name, f"{prefix}{version}*")
