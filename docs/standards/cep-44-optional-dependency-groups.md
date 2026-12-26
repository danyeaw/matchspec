# CEP 44: Optional dependency groups

Scope: the `extras` keyword and its flow-sequence syntax in `src/grammar.peg`. Dependency resolution and record metadata are outside the grammar.

Source: https://github.com/conda/ceps/blob/main/cep-0044.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| CEP 44 selects optional dependency groups with the `extras` keyword inside square brackets | MUST | `list_item`, `list_key` | Conforms | `tests/test_properties.py::test_extras_property_matching` |
| The `extras` value is a string or a list of strings | MUST | `list_value`, `flow_string`, `flow_sequence` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| List syntax follows YAML 1.2 flow sequences without newlines: a comma-separated sequence of strings wrapped in square brackets, with an optional trailing comma | MUST | `flow_sequence`, `flow_item`, `flow_bare_stop`, `flow_ws`, `flow_ws_char` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples`, `tests/test_invalid.py::test_malformed_flow_sequence_rejected` |
| All flow-sequence nodes MUST be strings | MUST | `flow_string`, `bare_flow_token` | Conforms | `tests/test_properties.py::test_extras_property_matching` |
| Whitespace around string entries MAY be present and MUST be ignored | MUST | `list_value`, `flow_item`, `flow_ws` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples`, `tests/test_properties.py::test_extras_property_matching` |
| Each group name MUST match `[a-z0-9_.+-]{1,64}` and invalid names MUST be rejected | MUST | `flow_string` | Validator-only | `tests/test_invalid.py::test_invalid_extras_entry_rejected` |
| Group names MUST be compared case-sensitively and MUST NOT be normalized | MUST | none | Informative | `tests/test_invalid.py::test_invalid_extras_entry_rejected` |
| A scalar value may be quoted with single or double quotes or written as a bare flow token | MUST | `flow_string`, `string`, `bare_flow_token` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| Referencing a group absent from a candidate record MUST NOT be an error and MUST NOT add dependencies | MUST | none | Informative | none |
| `info/index.json` MUST allow `extra_depends` mapping group names to lists of MatchSpecs and bump `schema_version` to `3` | MUST | none | Informative | none |
| Reserved keywords `when`, `extras`, and `flags` are excluded from the generic bracket item rule so malformed values do not fall through | informative | `reserved_key`, `generic_bracket_item` | Conforms | `tests/test_invalid.py::test_invalid_extras_entry_rejected`, `tests/test_invalid.py::test_unquoted_when_rejected` |
| Recipes MUST expose optional dependency groups under `requirements.extras` with the same `dict[str, list[MatchSpec]]` schema | MUST | none | Informative | none |
| When a `MatchSpec` matches an optional dependency group, its dependencies MUST be unioned with `depends` and resolved | MUST | none | Informative | none |

Notes:

- `EXTRA_NAME_RE` and `_validate_flow_items` in `tests/helpers.py` enforce the group-name regex, length limit, and empty-value rejection. Case-sensitive comparison, absent-group no-ops, and dependency unioning are resolution behavior outside `src/grammar.peg`; the parser preserves group-name case and does not normalize literals.
- Whitespace padding with spaces and tabs is accepted around flow-sequence entries by `flow_item` and around scalar values by `list_value`, and is not included in the extracted literal. Whitespace inside a quoted scalar is part of the literal value and is rejected by the group-name regex.
- Record metadata (`extra_depends`) and resolution behavior are outside `src/grammar.peg`; see [supporting-ceps.md](supporting-ceps.md) for CEP 34.
