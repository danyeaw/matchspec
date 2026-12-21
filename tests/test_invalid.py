import pytest
from hypothesis import given
from parsimonious.exceptions import ParseError

from helpers import parse_matchspec
from strategies import (
    bare_operator_specs,
    invalid_name_prefixes,
    specs_with_channel_whitespace,
    specs_with_compatible_release_glob,
    specs_with_embedded_comparison,
    specs_with_empty_build,
    specs_with_empty_property_value,
    specs_with_empty_version_operand,
    specs_with_operator_prefixed_build,
    specs_with_removed_provides_features,
    specs_with_tilde_build,
    specs_with_unbalanced_parentheses,
    specs_with_unknown_property_key,
    unclosed_bracket_specs,
    versions_containing_tilde,
    versions_starting_with_dash,
    versions_with_malformed_epoch,
    versions_with_non_ascii,
)


@given(spec=invalid_name_prefixes())
def test_invalid_name_prefix_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_with_non_ascii())
def test_non_ascii_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_with_malformed_epoch())
def test_malformed_epoch_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_starting_with_dash())
def test_dash_prefixed_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_containing_tilde())
def test_tilde_in_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_empty_version_operand())
def test_empty_version_operand_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_compatible_release_glob())
def test_compatible_release_with_glob_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_embedded_comparison())
def test_embedded_comparison_operator_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_unbalanced_parentheses())
def test_unbalanced_parentheses_in_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_empty_build())
def test_empty_build_value_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_tilde_build())
def test_tilde_in_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_operator_prefixed_build())
def test_operator_prefixed_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_channel_whitespace())
def test_whitespace_after_channel_separator_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_unknown_property_key())
def test_unknown_bracket_key_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_removed_provides_features())
def test_removed_provides_features_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_empty_property_value())
def test_empty_property_value_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=bare_operator_specs())
def test_bare_operator_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=unclosed_bracket_specs())
def test_unclosed_bracket_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)
