from hypothesis import given

from helpers import parse_name
from strategies import PACKAGE_NAME_STRATEGY


@given(name=PACKAGE_NAME_STRATEGY)
def test_basic_name_matching(name: str) -> None:
    assert parse_name(name) == name
