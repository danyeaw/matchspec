# CEP 43: Conditional dependencies

Scope: the `when` keyword and its syntax in `src/grammar.peg`. Solver evaluation of conditional dependencies is outside the grammar.

Source: https://github.com/conda/ceps/blob/main/cep-0043.md

| Clause | Level | Grammar rule | Status | Test reference |
| --- | --- | --- | --- | --- |
| CEP 43 extends CEP 29 with the `when` keyword inside square brackets | MUST | `when_item`, `when_key` | Conforms | `tests/test_properties.py::test_when_property_matching` |
| The `when` value MUST be a quoted string | MUST | `when_item`, `quoted_string`, `string` | Conforms | `tests/test_invalid.py::test_unquoted_when_rejected` |
| Quoted values follow Python string literal rules and are decoded before use | MUST | `quoted_string`, `single_quoted`, `double_quoted`, `escape` | Validator-only | `tests/test_examples.py::test_conditional_extras_flags_examples` |
| The `when` value contains a logical expression of one or more MatchSpec queries joined with `and`, `or`, and parentheses | MUST | `quoted_string` only | Open | `tests/test_properties.py::test_when_property_matching` |
| Inner MatchSpec queries use bracket syntax, except simple `name` and `version` queries without spaces | MUST | `quoted_string` only | Open | `tests/test_properties.py::test_when_property_matching` |
| An inner MatchSpec query MUST NOT have its own `when` field | MUST | `quoted_string` only | Open | `tests/test_properties.py::test_when_property_matching` |
| `when` is paired with its value using the bracket key-value separator | MUST | `bracket_separator` | Conforms | `tests/test_properties.py::test_conditional_extras_flags_combined` |
| Conditions are evaluated at solve time and ignored when false | MUST | none | informative | none |
| `info/index.json` `schema_version` MUST be bumped to `3` when conditional dependencies are used | MUST | none | informative | none |

Notes:

- The grammar treats the `when` value as an opaque quoted string. It does not parse the inner logical expression or enforce that inner MatchSpec queries avoid spaces, use bracket syntax, or omit nested `when` fields. `tests/helpers.py` only decodes the quoted string. These checks are recorded as Open.
- `when_item` uses the shared `bracket_separator`, so the comparison-operator extension documented in [cep-29-matchspec.md](cep-29-matchspec.md) also applies syntactically to `when`.
- Record metadata and solver behavior are outside `src/grammar.peg`; see [supporting-ceps.md](supporting-ceps.md) for CEP 34.
