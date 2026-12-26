# CEP 45: Simplified variant selection

Scope: the `flags` keyword and its flow-sequence syntax in `src/grammar.peg`. Solver variant selection and record metadata are outside the grammar.

Source: https://github.com/conda/ceps/blob/main/cep-0045.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| CEP 45 selects variants with the `flags` keyword inside the square brackets section | MUST | `list_item`, `list_key` | Conforms | `tests/test_properties.py::test_flags_property_matching` |
| The `flags` value is a string or a list of strings | MUST | `list_value`, `flow_string`, `flow_sequence` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| Each entry MUST match `^[a-z0-9_\*]+(:[a-z0-9_\*]+)?$` | MUST | `flow_string` | Validator-only | `tests/test_invalid.py::test_invalid_flags_entry_rejected`, `tests/test_examples.py::test_conditional_extras_flags_examples` |
| `*` in a flag is a glob operator with the same meaning as CEP 29 string matching | MUST | `flow_string` | Validator-only | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| List syntax follows YAML 1.2 flow sequences without newlines, with an optional trailing comma | MUST | `flow_sequence`, `flow_item`, `flow_bare_stop`, `flow_ws`, `flow_ws_char` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples`, `tests/test_invalid.py::test_malformed_flow_sequence_rejected` |
| Whitespace around string entries MAY be present and MUST be ignored | MUST | `list_value`, `flow_item`, `flow_ws` | Conforms | `tests/test_examples.py::test_conditional_extras_flags_examples`, `tests/test_properties.py::test_flags_property_matching` |
| Matching is simple exclusion: a package missing any listed flag is excluded | MUST | none | informative | none |
| `info/index.json` MUST support the `flags` field with record values matching `^[a-z0-9_]+(:[a-z0-9_]+)?$` and bump `schema_version` to `3` | MUST | none | informative | none |
| Recipes MUST support `build.flags = [str]` in the build section of each output | MUST | none | informative | none |
| Reserved keywords are excluded from the generic bracket item rule so malformed values do not fall through | informative | `reserved_key`, `generic_bracket_item` | Conforms | `tests/test_invalid.py::test_invalid_flags_entry_rejected` |

Notes:

- `FLAG_ENTRY_RE` and `_validate_flow_items` in `tests/helpers.py` enforce the flag entry regex, including `**` entries allowed by the CEP 45 regex.
- Whitespace padding with spaces and tabs is accepted around flow-sequence entries by `flow_item` and around scalar values by `list_value`, and is not included in the extracted literal. Whitespace inside a quoted scalar is part of the literal value and is rejected by the flag regex.
- Record metadata (`flags`) and solver selection behavior are outside `src/grammar.peg`; see [supporting-ceps.md](supporting-ceps.md) for CEP 34.
