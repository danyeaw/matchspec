import pytest
from hypothesis import given, strategies as st

from helpers import (
    parse_bracket_items,
    parse_build,
    parse_channel,
    parse_package,
    parse_path,
    parse_url,
)
from strategies import (
    COMMENT_STRATEGY,
    PACKAGE_NAME_STRATEGY,
    SPACED_OPERATORS,
    TRAILING_SPACES_STRATEGY,
    VERSION_STRATEGY,
)


@given(
    name=PACKAGE_NAME_STRATEGY,
    operator=st.sampled_from(SPACED_OPERATORS),
    version=VERSION_STRATEGY,
)
def test_version_operator_whitespace_matching(
    name: str,
    operator: str,
    version: str,
) -> None:
    spec = f"{name} {operator} {version}"
    parsed_name, parsed_version = parse_package(spec)
    assert parsed_name == name
    assert parsed_version == f"{operator} {version}"


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("demo", {"name": "demo"}),
        ("demo 1.0 build", {"name": "demo", "version": "1.0", "build": "build"}),
        ("demo [license=BSD]", {"name": "demo", "brackets": {"license": "BSD"}}),
        ("conda-forge::demo", {"channel": "conda-forge", "name": "demo"}),
        (
            "https://example.com/linux-64/demo-1.0-build.conda",
            {"url": "https://example.com/linux-64/demo-1.0-build.conda"},
        ),
        ("/tmp/demo-1.0-build.conda", {"path": "/tmp/demo-1.0-build.conda"}),
    ],
)
@given(
    leading=st.text(alphabet=" \t\r\n", max_size=4),
    spaces=TRAILING_SPACES_STRATEGY,
    comment=st.one_of(st.none(), st.just(""), COMMENT_STRATEGY),
)
def test_top_level_whitespace_and_comment_matching(
    spec: str,
    expected: dict[str, object],
    leading: str,
    spaces: str,
    comment: str | None,
) -> None:
    comment_text = "" if comment is None else f"#{comment}"
    decorated = f"{leading}{spec}{spaces}{comment_text}"
    if "name" in expected:
        assert parse_package(decorated) == (
            expected["name"],
            expected.get("version"),
        )
    if "build" in expected:
        assert parse_build(decorated) == expected["build"]
    if "brackets" in expected:
        assert parse_bracket_items(decorated) == expected["brackets"]
    if "channel" in expected:
        assert parse_channel(decorated) == expected["channel"]
    if "url" in expected:
        assert parse_url(decorated) == expected["url"]
    if "path" in expected:
        assert parse_path(decorated) == expected["path"]
