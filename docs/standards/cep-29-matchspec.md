# CEP 29: The MatchSpec query language

Scope: syntax comparison with `src/grammar.peg`. Matching semantics (how globs, regexes, channels, and versions are evaluated against package records) are outside the grammar.

Source: https://github.com/conda/ceps/blob/main/cep-0029.md

## Positional and bracket syntax

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| A MatchSpec string may use positional expressions, keyword expressions in square brackets, or both | MUST | `matchspec`, `package`, `brackets` | Conforms | `tests/test_examples.py::test_cep29_examples_parse` |
| Leading and trailing spaces are ignored | MUST | `matchspec`, `ws` | Conforms | `tests/test_whitespace.py::test_top_level_whitespace_and_comment_matching` |
| `name` is required; an empty name is written `*` | MUST | `package`, `name` | Conforms | `tests/test_names.py::test_basic_name_matching` |
| A channel or URL prefix followed by an artifact filename is rejected because an artifact filename is not a package name | informative | `channel_package`, `path`, `package` | Conforms | `tests/test_examples.py::test_channel_or_url_prefixed_artifact_rejected` |
| `version` is optional and `build` requires `version` | MUST | `package`, `version`, `build_suffix`, `equals_build_suffix`, `spaced_build_suffix` | Conforms | `tests/test_examples.py::test_cep29_examples_parse` |
| `channel`, `subdir`, and `namespace` are separated from `name`, `version`, and `build` by a single `:`; the namespace form is `:namespace:` | MUST | `channel`, `channel_suffix`, `namespace` | Conforms | `tests/test_channel.py::test_channel_namespace_matching` |
| `channel` allows names and full URLs; `namespace` is parsed and ignored | MUST | `channel_name`, `plain_channel_name`, `url_channel`, `namespace` | Conforms | `tests/test_channel.py::test_url_channel_namespace_matching` |
| Positional `name`, `version`, and `build` are separated by spaces or a single `=`; separator types MUST NOT be mixed | MUST | `version`, `fuzzy_version`, `spaced_version`, `operator_version`, `equals_build_suffix`, `spaced_build_suffix`, `build_separator` | Conforms | `tests/test_invalid.py::test_mixed_separators_rejected`, `tests/test_build.py::test_spaced_build_matching`, `tests/test_build.py::test_equals_separated_build_matching` |
| `subdir` MUST use a known subdir identifier | MUST | `subdir`, `channel_name`, `plain_channel_with_subdir`, `url_channel_with_subdir` | Conforms | `tests/test_channel.py::test_positional_known_subdir_matching`, `tests/test_channel.py::test_channel_known_subdir_matching`, `tests/test_channel.py::test_unknown_trailing_channel_component_is_channel_path` |
| Keyword expressions are enclosed in a single set of square brackets after the positional expressions | MUST | `brackets`, `bracket_entry` | Conforms | `tests/test_brackets.py::test_bracketed_version_matching` |
| Keyword pairs join the target record field and value with `=` | MUST | `bracket_item`, `bracket_separator`, `key`, `value` | Conforms | `tests/test_properties.py::test_bracket_property_matching` |
| Keyword pairs are separated by commas; spaces around comma separators are ignored | MUST | `item_separator` | Conforms | `tests/test_properties.py::test_multiple_bracket_properties_matching` |
| Spaces as keyword separators are historically allowed but SHOULD NOT be used | SHOULD | `item_separator` | Conforms | `tests/test_properties.py::test_multiple_bracket_properties_matching` |
| Quoted values follow Python string literal rules | MUST | `string`, `single_quoted`, `double_quoted`, `escape` | Conforms | `tests/test_examples.py::test_quoted_bracket_values`, `tests/test_examples.py::test_escaped_newline_in_quoted_value_accepted` |
| A value MUST be quoted if it contains spaces, commas, equal signs, or square brackets | MUST | `value`, `value_atom`, `bracket_item` | Conforms | `tests/test_invalid.py::test_invalid_bracket_syntax_rejected`, `tests/test_invalid.py::test_unquoted_bracket_version_operator_rejected`, `tests/test_examples.py::test_quoted_bracket_values` |
| Keyword expressions override positional values, except `name` is ignored | MUST | `brackets`, `package` | Informative | `tests/test_properties.py::test_channel_conflicting_bracket_properties_matching` |
| Unknown keyword keys are not forbidden by CEP 29; this parser rejects them via an allowlist | informative | `bracket_item`, `key` | Validator-only | `tests/test_invalid.py::test_unknown_bracket_key_rejected` |
| Excluded legacy forms `[optional]`, `(optional=True)`, `@feature`, and `channel[subdir]::name` are rejected | informative | `brackets`, `package`, `channel_package` | Conforms | `tests/test_invalid.py::test_excluded_legacy_syntax_rejected` |

Notes:

- Known subdirs are matched by the `subdir` rule using the static conda `KNOWN_SUBDIRS` list. A trailing component that is not in that list stays part of `channel_name`, matching conda's split behavior; bracket `[subdir=...]` values remain match expressions.
- CEP 29 Appendix C allows parsing an artifact URL into a MatchSpec. Plain artifact URLs are accepted through the `url` rule, while `channel::filename` and `url::filename` forms are rejected by `channel_package`. Artifact URLs use the same RFC 3986 authority rules as channel URLs and have no query: `?` is rejected, and `#` starts a trailing comment. Local filesystem paths are a repository extension accepted through `local_path`, which cannot begin with a `scheme://` prefix.
- Keyword pairs use a single `=` separator. Comparison operators belong in the value, and values containing equal signs must be quoted, for example `[version='==1.0']` or `[version='>=1.0']`.
- Keyword override semantics are consumer resolution behavior and are not implemented by this parser; it extracts both positional and bracket values.
- Quoting follows a common subset of Python string literal rules: single- and double-quoted strings with backslash escapes and line continuations. Raw, bytes, and triple-quoted string prefixes are not supported, and the grammar accepts backslash escapes that Python treats as invalid escape sequences.

## Version rules

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Version clauses are separated by logical OR and `,` (AND); `,` has higher precedence; parentheses may override precedence | MUST | `version_or`, `version_and`, `version_group` | Conforms | `tests/test_versions.py::test_structured_version_expressions` |
| A version clause is a literal, an operator plus a literal, a literal with globs, or a single glob | MUST | `version_clause`, `version_operator`, `version_operand`, `version_operand_chars` | Conforms | `tests/test_versions.py::test_structured_version_expressions`, `tests/test_globs.py::test_glob_version_matching` |
| Version operators are `==`, `!=`, `~=`, `<=`, `>=`, `<`, `>`, and fuzzy `=` | MUST | `operator`, `eq`, `version_operator` | Conforms | `tests/test_versions.py::test_basic_version_matching`, `tests/test_examples.py::test_bracket_quoted_version_operator_extraction` |
| `~=` is deprecated but remains valid | informative | `operator`, `version_operator` | Conforms | `tests/test_versions.py::test_basic_version_matching` |
| Regex clauses use `^...$` syntax; glob `*` is accepted in version operands except with `~=`, `<`, `<=`, `>`, or `>=` | MUST | `regex_version`, `version_operand_chars`, `version_operand_nostar` | Conforms | `tests/test_versions.py::test_structured_version_expressions`, `tests/test_globs.py::test_glob_version_matching` |
| Advanced regex expressions such as lookaround and backreferences SHOULD NOT be allowed | SHOULD NOT | `regex_version`, `regex_escape`, `regex_char`, `regex_lookaround` | Conforms | `tests/test_invalid.py::test_advanced_regex_version_rejected` |
| Spaces between operators and operands and around boolean separators are allowed and ignored | SHOULD | `version_clause`, `version_or`, `version_and`, `ws` | Conforms | `tests/test_whitespace.py::test_version_operator_whitespace_matching`, `tests/test_examples.py::test_boolean_version_separator_whitespace` |
| With `name` and `version` only, `name=1.8` and `name =1.8` denote fuzzy equality and `name 1.8` denotes exact equality | MUST | `fuzzy_version`, `spaced_version`, `operator_version`, `eq` | Conforms | `tests/test_examples.py::test_cep29_examples_parse`, `tests/test_versions.py::test_basic_version_matching` |
| With `name`, `version`, and `build`, spaces pair with spaces and `=` pairs with `=`; mixing is forbidden | MUST | `fuzzy_version`, `spaced_version`, `operator_version`, `equals_build_suffix`, `spaced_build_suffix`, `build_suffix` | Conforms | `tests/test_examples.py::test_cep29_examples_parse`, `tests/test_invalid.py::test_mixed_separators_rejected` |
| Operators directly after the name leave the build separator unrestricted | informative | `operator_version`, `build_suffix` | Conforms | `tests/test_build.py::test_spaced_build_matching`, `tests/test_build.py::test_equals_separated_build_matching` |
| Version clause semantic validation (malformed epochs, embedded operators) | MUST | `version_clause`, `version_operand` | Validator-only | `tests/test_invalid.py::test_embedded_comparison_operator_rejected`, `tests/test_invalid.py::test_malformed_epoch_rejected` |
| Glob `*` is rejected in version operands with `~=`, `<`, `<=`, `>`, or `>=`, including trailing `.*`; the rule is stated in the CEP 29 Rationale (citing ceps PR 60), not in the normative text | informative | `restricted_version_clause`, `restricted_operator`, `version_operand_nostar`, `operator_version` | Conforms | `tests/test_invalid.py::test_ordered_operator_with_glob_rejected`, `tests/test_invalid.py::test_compatible_release_with_glob_rejected` |

Notes:

- The grammar preserves whitespace inside the parsed version text; it does not normalize spaces away. Normalization and matching belong to callers.
- `regex_version` rejects lookaround constructs (`(?=`, `(?!`, `(?<=`, `(?<!`) and backslash-digit escape sequences (backreferences); literal groups, non-capturing and named groups, and escaped characters remain accepted. The validator skips semantic checks for regex operands.
- `build_suffix` remains the unrestricted build suffix used by `operator_version`. `equals_build_suffix` and `spaced_build_suffix` enforce the CEP 29 separator pairing for `fuzzy_version` and `spaced_version`.
- Ordered-operator globs such as `>=1.0*` and `>=1.0.*` are rejected. conda accepts the trailing `.*` form with a deprecation warning, so this parser intentionally diverges from conda for these forms.

## Channel and namespace handling

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Channels are matched with the same string rules as other fields, and names are promoted to URLs before comparison | MUST | `channel_name`, `plain_channel_name`, `url_channel` | Validator-only | `tests/test_channel.py::test_channel_package_matching`, `tests/test_channel.py::test_url_channel_namespace_matching` |
| A namespace prefix with `:namespace:` is accepted without a channel, while `::` requires a channel | MUST | `channel`, `channel_suffix`, `namespace` | Conforms | `tests/test_channel.py::test_channel_namespace_without_channel_matching`, `tests/test_invalid.py::test_bare_double_colon_channel_rejected` |
| A URL channel may include an RFC 3986 authority (userinfo, host or IPv6 literal, optional port), path, and subdir path component | MUST | `url_channel`, `url_authority`, `url_userinfo`, `url_reg_name`, `ip_literal`, `ipv6_address`, `ipvfuture`, `url_port`, `url_channel_path` | Conforms | `tests/test_channel.py::test_url_channel_namespace_matching`, `tests/test_channel.py::test_channel_subdir_matching`, `tests/test_channel.py::test_url_channel_with_ipv6_matching`, `tests/test_channel.py::test_url_channel_with_userinfo_matching`, `tests/test_channel.py::test_malformed_authority_url_channel_rejected`, `tests/test_channel.py::test_authority_url_channel_property_matching` |

## Repository extensions

These forms are accepted by the grammar beyond the syntax defined by CEP 29. They are kept because the test suite covers them.

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Local filesystem paths to package artifacts are accepted as MatchSpec input | informative | `local_path`, `url_extension` | Extension | `tests/test_paths.py::test_package_path_matching` |
| A trailing `#` comment is allowed after the MatchSpec | informative | `comment` | Extension | `tests/test_examples.py::test_comment_forms` |
| The legacy `name@` track-feature form is accepted (pending deprecation) | informative | `legacy_track_feature` | Extension | `tests/test_properties.py::test_legacy_track_feature_matching` |

## Validator-only semantic rules

These rules are enforced by `tests/helpers.py` and the test allowlists in `tests/strategies.py`, not by `src/grammar.peg`. Supporting standards supply the underlying requirements where cited.

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Unknown keyword keys are not forbidden by CEP 29; the validator rejects them via the `KNOWN_PROPERTY_KEYS` allowlist | informative | `bracket_item`, `key` | Validator-only | `tests/test_invalid.py::test_unknown_bracket_key_rejected` |
| `build` values enforce the CEP 26 build-string rule (`[A-Za-z0-9_.+]+`), allowing a single `*` glob in MatchSpec build expressions and rejecting `**`, `~`, leading comparison operators, non-ASCII characters, and strings over 64 characters | MUST | `build_value`, `field_atom` | Validator-only | `tests/test_invalid.py::test_disallowed_build_character_rejected`, `tests/test_invalid.py::test_tilde_in_build_rejected`, `tests/test_invalid.py::test_operator_prefixed_build_rejected`, `tests/test_invalid.py::test_non_ascii_build_rejected`, `tests/test_invalid.py::test_double_star_glob_rejected`, `tests/test_invalid.py::test_too_long_build_rejected`, `tests/test_invalid.py::test_glob_build_in_artifact_rejected` |
| Bracket `version`, `build`, `build_number`, `md5`, `sha256`, and `subdir` values have semantic validation rules | informative | `bracket_item`, `value` | Validator-only | `tests/test_invalid.py::test_invalid_build_number_rejected`, `tests/test_invalid.py::test_invalid_checksum_rejected`, `tests/test_invalid.py::test_ordered_subdir_rejected` |
