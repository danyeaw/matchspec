import pytest
from hypothesis import example, given, strategies as st
from parsimonious.exceptions import ParseError

from helpers import parse_matchspec
from strategies import (
    specs_with_advanced_regex_versions,
    bare_operator_specs,
    invalid_name_prefixes,
    invalid_name_shapes,
    names_with_non_ascii,
    specs_with_channel_whitespace,
    specs_with_compatible_release_glob,
    specs_with_disallowed_build_characters,
    specs_with_embedded_comparison,
    specs_with_empty_build,
    specs_with_empty_property_value,
    specs_with_empty_version_operand,
    specs_with_glob_build_artifacts,
    specs_with_invalid_artifacts,
    specs_with_invalid_bracket_syntax,
    specs_with_invalid_build_numbers,
    specs_with_invalid_channel,
    specs_with_invalid_checksums,
    specs_with_invalid_extras,
    specs_with_invalid_flags,
    specs_with_invalid_structured_version,
    specs_with_invalid_when_expression,
    specs_with_malformed_flow_sequence,
    specs_with_mixed_separators,
    specs_with_namespace_whitespace,
    specs_with_non_ascii_build,
    specs_with_operator_prefixed_build,
    specs_with_quoted_positional_build,
    specs_with_ordered_operator_globs,
    specs_with_ordered_subdirs,
    specs_with_removed_provides_features,
    specs_with_stray_closing_bracket,
    specs_with_tilde_build,
    specs_with_too_long_build,
    specs_with_too_long_name,
    specs_with_too_long_version,
    specs_with_unbalanced_parentheses,
    specs_with_unknown_property_key,
    specs_with_unquoted_bracket_version_operators,
    specs_with_unquoted_when,
    unclosed_bracket_specs,
    versions_containing_tilde,
    versions_starting_with_dash,
    versions_with_digit_run_overflow,
    versions_with_disallowed_characters,
    versions_with_empty_segments,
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


@given(spec=versions_with_disallowed_characters())
def test_disallowed_version_character_rejected(spec: str) -> None:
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


@given(spec=specs_with_ordered_operator_globs())
@example(spec="pkg>=1.0*")
@example(spec="pkg>=1.0.*")
@example(spec="pkg<1.0.*")
@example(spec="pkg>=(1.0*)")
def test_ordered_operator_with_glob_rejected(spec: str) -> None:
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


@given(spec=specs_with_mixed_separators())
def test_mixed_separators_rejected(spec: str) -> None:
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


@given(spec=specs_with_disallowed_build_characters())
def test_disallowed_build_character_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_operator_prefixed_build())
def test_operator_prefixed_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_quoted_positional_build())
def test_quoted_positional_build_rejected(spec: str) -> None:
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


@given(spec=invalid_name_shapes())
def test_invalid_name_shape_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=names_with_non_ascii())
def test_non_ascii_name_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_artifacts())
def test_invalid_artifact_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(
    spec=st.sampled_from(
        [
            "foo[optional]",
            "foo(optional=True)",
            "@mkl",
            "conda-forge[subdir=linux-64]::foo",
        ]
    )
)
def test_excluded_legacy_syntax_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_glob_build_artifacts())
def test_glob_build_in_artifact_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_build_numbers())
def test_invalid_build_number_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_checksums())
def test_invalid_checksum_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_ordered_subdirs())
def test_ordered_subdir_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_non_ascii_build())
def test_non_ascii_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_namespace_whitespace())
def test_whitespace_after_namespace_separator_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_structured_version())
def test_invalid_structured_version_expression_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_advanced_regex_versions())
def test_advanced_regex_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(
    spec=st.sampled_from(
        [
            "pkg>=^1.0$",
            "pkg=^1.0$",
            "pkg==^1.0$",
            "pkg>=(1.0|2.0)",
            "pkg=(1.0|2.0)",
            "pkg =((a|b),c)",
            "pkg[version='>=^1.0$']",
            "pkg[version='=(1.0|2.0)']",
        ]
    )
)
def test_operator_with_regex_or_group_operand_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_stray_closing_bracket())
def test_stray_closing_bracket_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_bracket_syntax())
def test_invalid_bracket_syntax_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_unquoted_bracket_version_operators())
def test_unquoted_bracket_version_operator_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_unquoted_when())
def test_unquoted_when_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_when_expression())
def test_invalid_when_expression_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_extras())
def test_invalid_extras_entry_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_flags())
def test_invalid_flags_entry_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_malformed_flow_sequence())
def test_malformed_flow_sequence_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_invalid_channel())
def test_invalid_channel_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


def test_bare_double_colon_channel_rejected() -> None:
    with pytest.raises(ParseError):
        parse_matchspec("::demo")


@given(spec=specs_with_too_long_name())
def test_too_long_name_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_too_long_build())
def test_too_long_build_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=specs_with_too_long_version())
def test_too_long_version_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_with_digit_run_overflow())
def test_digit_run_overflow_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)


@given(spec=versions_with_empty_segments())
def test_empty_version_segment_rejected(spec: str) -> None:
    with pytest.raises(ParseError):
        parse_matchspec(spec)
