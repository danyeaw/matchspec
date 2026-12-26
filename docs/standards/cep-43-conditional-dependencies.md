# CEP 43: Conditional dependencies

Scope: the `when` keyword and its syntax in `src/grammar.peg`. Solver evaluation of conditional dependencies is outside the grammar.

Source: https://github.com/conda/ceps/blob/main/cep-0043.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| CEP 43 extends CEP 29 with the `when` keyword inside square brackets | MUST | `when_item`, `when_key` | Conforms | `tests/test_properties.py::test_when_property_matching` |
| The `when` value MUST be a quoted string | MUST | `when_item`, `quoted_string`, `string` | Conforms | `tests/test_invalid.py::test_unquoted_when_rejected` |
| Quoted values follow Python string literal rules and are decoded before use | MUST | `quoted_string`, `single_quoted`, `double_quoted`, `escape` | Validator-only | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| The `when` value contains a logical expression of one or more MatchSpec queries joined with `and`, `or`, and parentheses | MUST | `when_item`, `quoted_string` | Validator-only | `tests/test_examples.py::test_when_inner_expressions`, `tests/test_properties.py::test_when_property_matching` |
| Inner MatchSpec queries use bracket syntax, except simple `name` and `version` queries without spaces | MUST | `when_item`, `quoted_string` | Validator-only | `tests/test_examples.py::test_when_inner_expressions`, `tests/test_invalid.py::test_invalid_when_expression_rejected` |
| An inner MatchSpec query MUST NOT have its own `when` field | MUST | `when_item`, `brackets` | Validator-only | `tests/test_invalid.py::test_invalid_when_expression_rejected` |
| `when` is paired with its value using the bracket key-value separator | MUST | `bracket_separator` | Conforms | `tests/test_properties.py::test_conditional_extras_flags_combined` |
| Conditions are evaluated at solve time and ignored when false | MUST | none | informative | none |
| `info/index.json` `schema_version` MUST be bumped to `3` when conditional dependencies are used | MUST | none | informative | none |
| A `when` condition evaluates to true when it matches a package record potentially present in the proposed solution | MUST | none | informative | none |
| A `when` condition evaluates to true when it matches a virtual package present in the target system | MUST | none | informative | none |
| For `run_exports` only, a `when` condition evaluates to true when it matches a field injected in the evaluation context | MUST | none | informative | none |
| When present in `run_exports.json`, `schema_version` MUST be bumped to `2` | MUST | none | informative | none |
| `repodata.json` documents and their variants MUST NOT include records of packages whose `info/index.json` has `schema_version` >= `3` | MUST NOT | none | informative | none |

Notes:

- The grammar treats the `when` value as an opaque quoted string. `_validate_when_expression` in `tests/helpers.py` decodes it and validates the inner logical expression: `and`/`or` operators with required surrounding whitespace, parentheses, bracket-syntax MatchSpec leaves, and simple no-space `name` or `name{operator}version` leaves. It also rejects nested `when` fields, non-bracket leaves with positional builds, channel or path prefixes, comments, and legacy track-feature forms. Conditions are evaluated at solve time by the solver, not by this repository.
- `when_item` uses the shared single-`=` `bracket_separator`; comparison operators belong in the quoted value. Record metadata and solver behavior are outside `src/grammar.peg`; see [supporting-ceps.md](supporting-ceps.md) for CEP 34.
