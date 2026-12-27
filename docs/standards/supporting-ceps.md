# Supporting CEPs

Scope: supporting standards referenced by CEP 29, 43, 44, and 45. Clauses that touch MatchSpec syntax, MatchSpec inputs, or the identifier and record constraints those inputs rely on are listed. Archive formats, ordering algorithms, resolution behavior, and matching semantics are outside `src/grammar.peg`.

## CEP 26: Identifying packages and channels

Source: https://github.com/conda/ceps/blob/main/cep-0026.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Distributable package names MUST match the CEP 26 regex; virtual package names MUST match the virtual-name regex | MUST | `name` | Validator-only | `tests/test_invalid.py::test_invalid_name_shape_rejected`, `tests/test_names.py::test_basic_name_matching`, `tests/test_globs.py::test_double_star_and_internal_star_name_matching` |
| Package names MUST NOT exceed 64 characters | MUST | `name` | Validator-only | `tests/test_invalid.py::test_too_long_name_rejected`, `tests/test_names.py::test_basic_name_matching` |
| Version strings allow digits, periods, letters, underscores, plus signs, and exclamation marks; CEP 33 extends CEP 26 to allow uppercase letters and dashes; maximum length is 64 characters | MUST | `version_operand_chars` | Validator-only | `tests/test_invalid.py::test_disallowed_version_character_rejected`, `tests/test_invalid.py::test_non_ascii_version_rejected`, `tests/test_invalid.py::test_too_long_version_rejected`, `tests/test_versions.py::test_version_literal_matching` |
| Build strings MUST match `^[a-zA-Z0-9_\.+]+$` | MUST | `build_value`, `field_atom` | Validator-only | `tests/test_invalid.py::test_disallowed_build_character_rejected`, `tests/test_invalid.py::test_non_ascii_build_rejected`, `tests/test_invalid.py::test_tilde_in_build_rejected`, `tests/test_invalid.py::test_operator_prefixed_build_rejected`, `tests/test_globs.py::test_double_star_version_and_build_matching`, `tests/test_invalid.py::test_glob_build_in_artifact_rejected`, `tests/test_globs.py::test_globbed_build_allowed_in_matchspec_but_not_artifact` |
| Build strings MUST NOT exceed 64 characters | MUST | `build_value`, `field_atom` | Validator-only | `tests/test_invalid.py::test_too_long_build_rejected`, `tests/test_build.py::test_spaced_build_matching` |
| Artifact extensions MUST match `^[a-z0-9](\.?[a-z0-9])*$`; the ecosystem recognizes `.tar.bz2` and `.conda` | MUST | `url_extension` | Conforms | `tests/test_examples.py::test_artifact_extensions` |
| Artifact filenames use `<package name>-<version string>-<build string>.<extension>` | MUST | `url`, `local_path`, `path_filename`, `url_extension` | Conforms | `tests/test_paths.py::test_package_path_matching`, `tests/test_urls.py::test_package_url_matching`, `tests/test_examples.py::test_artifact_shaped_filenames_parse_as_paths`, `tests/test_examples.py::test_non_artifact_extension_names_parse_as_packages` |
| Channel names and subdir-qualified channel prefixes are accepted as positional input | MUST | `channel_name`, `plain_channel_name`, `url_channel`, `namespace` | Conforms | `tests/test_channel.py::test_channel_package_matching`, `tests/test_channel.py::test_channel_subdir_matching` |
| Subdir names MUST be `noarch` or `{os}-{arch}` and MUST NOT exceed 32 characters | MUST | `subdir` | Conforms | `tests/test_channel.py::test_positional_known_subdir_matching`, `tests/test_channel.py::test_channel_known_subdir_matching` |
| Channel base URL path components MUST match `^[a-z0-9_][a-z0-9_.-]*$` and MUST NOT exceed 128 characters | MUST | `plain_channel_name`, `url_channel_path`, `url_path_char` | Validator-only | `tests/test_invalid.py::test_invalid_channel_rejected`, `tests/test_channel.py::test_channel_package_matching`, `tests/test_channel.py::test_channel_length_boundaries`, `tests/test_globs.py::test_double_star_and_internal_star_channel_matching` |
| URL authority and path follow RFC 3986: userinfo, reg-name or IP literal host, optional port, and `/`-rooted path characters with percent-encoding; query and fragment are not part of the path | MUST | `url_authority`, `url_userinfo`, `url_reg_name`, `ip_literal`, `ipv6_address`, `ipvfuture`, `url_port`, `url_path_char`, `url_artifact_path` | Conforms | `tests/test_channel.py::test_authority_url_channel_property_matching`, `tests/test_channel.py::test_malformed_authority_url_channel_rejected`, `tests/test_examples.py::test_url_authority_and_path_matching`, `tests/test_examples.py::test_malformed_url_rejected` |
| Label names MUST match `^[a-zA-Z][0-9a-zA-Z_\-\./]*$` and MUST NOT exceed 128 characters | MUST | `plain_channel_name` | Validator-only | `tests/test_invalid.py::test_invalid_channel_rejected`, `tests/test_channel.py::test_label_channel_matching`, `tests/test_channel.py::test_channel_length_boundaries` |
| Distribution strings are not MatchSpec-like specifiers | informative | `local_path` | Extension | `tests/test_paths.py::test_package_path_matching` |

Notes:

- The grammar `name` rule accepts `[A-Za-z0-9_.*-]+` so it can represent globs and invalid shapes for the validator to reject. The CEP 26 regex checks live in `tests/helpers.py` and `tests/strategies.py`.
- The RFC 3986 rows are enforced by the grammar. `file://` channels are the one exception to the path-component row: `_validate_channel_components` in `tests/helpers.py` skips the path regex and length checks for them, while label checks still apply. A drive prefix such as `file:///C:/channel` is accepted by `file_drive`.
- Length limits for package names, versions, and builds are enforced in `tests/helpers.py` by `_validate_name`, `_validate_version_operand`, and `_validate_build`.
- `_validate_build` in `tests/helpers.py` enforces the CEP 26 build-string regex `[A-Za-z0-9_.+]+` for build values and artifact filenames. MatchSpec build match expressions additionally accept `*` globs anywhere, including repeated `**`; artifact filename builds reject globs. Builds over 64 characters are rejected.
- Positional `subdir` uses the static conda `KNOWN_SUBDIRS` list; bracket `[subdir=...]` values are not restricted to that list or checked against the CEP 26 `{os}-{arch}` pattern or 32-character limit. Channel path components and labels are validated by `_validate_channel`, `_validate_channel_value`, and `_validate_channel_components` in `tests/helpers.py`.
- Glob names and channel path components are validated with `_glob_candidates` in `tests/helpers.py`. Each star run is replaced with a placeholder character, removed, or removed together with an adjacent hyphen, and the candidate must match the CEP 26 name or channel regex. Names such as `**foo`, `foo**`, `foo*bar`, and `*-name` therefore parse, while literal shapes that no valid name can match, such as a leading dash or a `.-` sequence, remain rejected.


## CEP 33: Version literals and their ordering

Source: https://github.com/conda/ceps/blob/main/cep-0033.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Version literals use alphanumeric segments separated by `.` and `_`; dashes are historically allowed | MUST | `version_operand_chars` | Validator-only | `tests/test_invalid.py::test_disallowed_version_character_rejected`, `tests/test_versions.py::test_version_literal_matching` |
| Consecutive runs of digits MUST NOT exceed `2^31-1` | MUST | `version_operand_chars` | Validator-only | `tests/test_invalid.py::test_digit_run_overflow_rejected`, `tests/test_versions.py::test_version_literal_matching` |
| Empty segments SHOULD NOT be allowed | SHOULD | `version_operand_chars` | Validator-only | `tests/test_invalid.py::test_empty_version_segment_rejected`, `tests/test_versions.py::test_version_literal_matching` |
| A single trailing underscore MAY be used | informative | `version_operand_chars` | Validator-only | `tests/test_versions.py::test_version_literal_matching`, `tests/test_invalid.py::test_empty_version_segment_rejected` |
| A single epoch number followed by `!` MAY prefix the literal | MAY | `version_operand_chars` | Validator-only | `tests/test_invalid.py::test_malformed_epoch_rejected` |
| A single local version prefixed by `+` MAY follow the literal | informative | `version_operand_chars` | Validator-only | `tests/test_versions.py::test_structured_version_expressions`, `tests/test_invalid.py::test_disallowed_version_character_rejected` |
| Version comparison and ordering rules | MUST | none | Informative | none |

Notes:

- `version_operand_chars` accepts any non-delimiter character at the grammar level. `_validate_version_operand` in `tests/helpers.py` restricts each operand to `[A-Za-z0-9._+!*-]`. CEP 33 extends CEP 26 to allow uppercase letters and historically dashes; the validator follows CEP 33. Malformed-epoch, maximum-length, digit-run, and empty-segment checks are also in `tests/helpers.py`.
- Version comparison and ordering are matching semantics outside the grammar.

## CEP 34: Contents of conda packages (`info/index.json`)

Source: https://github.com/conda/ceps/blob/main/cep-0034.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| `name`, `version`, and `build` fields follow CEP 26 and CEP 33 syntax | MUST | `name`, `version_operand_chars`, `build_value` | Validator-only | `tests/test_properties.py::test_bracket_property_matching` |
| `depends` and `constrains` are lists of valid positional MatchSpec strings | MUST | `matchspec`, `package` | Informative | none |
| `run_exports.json` contains MatchSpec strings | MUST | `matchspec` | Informative | none |
| Package record fields are matchable as bracket keywords | MUST | `bracket_item`, `key`, `value` | Validator-only | `tests/test_properties.py::test_cep_record_property_matching` |
| `schema_version` is bumped to `3` by CEP 43, CEP 44, and CEP 45 | MUST | none | Informative | none |
| Other package metadata files and directory rules | informative | none | Informative | none |

Notes:

- The grammar parses any MatchSpec form; it does not restrict strings stored in `depends` or `constrains` to the positional-only subset. That restriction is an `info/index.json` record validation rule outside the parser, so the row is recorded as Informative.
- Record schema fields are outside the grammar. Known bracket keys are limited by `KNOWN_PROPERTY_KEYS` in `tests/strategies.py`.

## CEP 35: Distributable package artifact file formats

Source: https://github.com/conda/ceps/blob/main/cep-0035.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| `.tar.bz2` and `.conda` artifact filenames use `{name}-{version}-{build}.{extension}` | MUST | `url_extension`, `url`, `local_path`, `path_filename` | Conforms | `tests/test_examples.py::test_artifact_extensions`, `tests/test_paths.py::test_package_path_matching`, `tests/test_examples.py::test_artifact_shaped_filenames_parse_as_paths`, `tests/test_examples.py::test_non_artifact_extension_names_parse_as_packages` |
| Filename components follow CEP 26 package name, version, and build rules | MUST | `url`, `local_path` | Validator-only | `tests/test_invalid.py::test_invalid_artifact_rejected` |
| Archive internal layout and compression rules | MUST | none | Informative | none |

Notes:

- The grammar recognizes the filename shapes through `url_extension` and path or URL rules. Local paths additionally require at least two `-` before the extension (`artifact_stem_shape`), so `foo.conda` parses as a package name. `_validate_artifact_filename` in `tests/helpers.py` splits the stem and validates the name, version, and build components.
- A valid package name with the same shape as an artifact filename, such as `my-pkg-name.conda`, parses as a local artifact path. A MatchSpec cannot distinguish the two, so this precedence is an expected repository-extension behavior rather than an open gap.
- Archive layout belongs to artifact packaging, not MatchSpec parsing.

## CEP 36: Package metadata files served by conda channels

Source: https://github.com/conda/ceps/blob/main/cep-0036.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| Repodata package records follow the CEP 34 schema and are the targets of MatchSpec keyword expressions | MUST | `bracket_item`, `key`, `value` | Validator-only | `tests/test_properties.py::test_cep_record_property_matching` |
| `md5` and `sha256` record fields MAY be matched as bracket keywords with checksum values | MUST | `value`, `value_atom` | Validator-only | `tests/test_properties.py::test_checksum_property_matching`, `tests/test_invalid.py::test_invalid_checksum_rejected` |
| Additional record metadata keys (`size`, `legacy_bz2_md5`, `legacy_bz2_size`, and similar) are matchable as bracket keywords | MUST | `bracket_item`, `key`, `value` | Validator-only | `tests/test_properties.py::test_cep_record_property_matching` |
| Unknown or unsupported bracket keys are rejected by this parser's key allowlist | SHOULD | `bracket_item`, `key` | Validator-only | `tests/test_invalid.py::test_unknown_bracket_key_rejected` |
| Repodata variants, compression, signatures, and top-level `repodata.json` schema | MUST | none | Informative | none |

Notes:

- CEP 36 record metadata fields become MatchSpec bracket keywords via `KNOWN_PROPERTY_KEYS` and `CEP_RECORD_PROPERTY_KEYS` in `tests/strategies.py`.
- Checksum character and length rules are enforced by `_validate_checksum` in `tests/helpers.py`; the grammar only parses generic key-value syntax.

## Draft CEPs: Wheel support (CEP 51, CEP 52, CEP 53)

Source: https://github.com/conda/ceps/pull/145

These CEPs are drafts and have not been approved. CEP 51 covers the ecosystem overview, CEP 52 specifies wheel records in repodata under the `v3` revision, and CEP 53 specifies how conda clients consume and install wheels.

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| `.whl` is accepted as an artifact extension for pure Python wheels | informative | `url_extension` | Draft | `tests/test_examples.py::test_artifact_extensions` |

Notes:

- CEP 35 defines only `.tar.bz2` and `.conda` artifact formats. `.whl` support is declared by draft CEP 52 for repodata and draft CEP 53 for conda clients.
- The grammar recognizes `.whl` in artifact URLs and local paths via `url_extension`; record publishing, solving, and installation semantics are outside the grammar.
