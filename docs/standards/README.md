# MatchSpec grammar and CEP standards

This directory compares `src/grammar.peg` with the conda Enhancement Proposals (CEPs) that define MatchSpec syntax.

## Scope

- The comparison basis is `src/grammar.peg` only.
- Semantic checks in `tests/helpers.py` (version, build, checksum, `build_number`, and subdir validation) and the known-key allowlist `KNOWN_PROPERTY_KEYS` in `tests/strategies.py` are outside the grammar comparison. They are marked Validator-only in the tables and are not scored against the grammar.
- Primary standards are CEP 29 (MatchSpec), CEP 43 (conditional dependencies), CEP 44 (optional dependency groups), and CEP 45 (simplified variant selection).
- Supporting standards are CEP 26 (names and channels), CEP 33 (version literals), CEP 34 (`info/index.json`), CEP 35 (artifact formats), and CEP 36 (repodata package records).
- Draft CEPs 51, 52, and 53 (wheel support) are tracked separately because they have not been approved.
- A MUST-level grammar conflict is fixed in the grammar. SHOULD-level items and repository extensions are documented, not changed.

## Status legend

| Status | Meaning |
| --- | --- |
| Conforms | The grammar implements the clause. |
| Extension | The grammar accepts syntax beyond the cited CEPs. These forms are kept because tests cover them. |
| Validator-only | The clause is enforced by `tests/helpers.py` or `tests/strategies.py`, not by the grammar. |
| Draft | The clause is defined by a draft CEP that has not yet been approved. |
| Open | A known gap or deferred semantic check that the grammar or validator does not enforce. |
| Informative | The clause targets package metadata, solver behavior, or another area outside the grammar and validator; it is recorded for traceability and makes no conformance claim. |

## Behavior change: mixed separators

CEP 29 forbids mixing spaces and `=` between `name`, `version`, and `build`. The grammar now rejects forms such as `foo=1.0 py27`, `foo 1.0=py27`, and `foo ==1.0=py27`. Callers that relied on those mixed forms will receive a parse error. The accepted forms are `foo 1.0 py27`, `foo=1.0=py27`, `foo==1.0=py27`, `foo>=1.0=py27`, and `foo>=1.0 py27`.

## Index

| Document | Standards | Content |
| --- | --- | --- |
| [cep-29-matchspec.md](cep-29-matchspec.md) | CEP 29 | Positional and bracket syntax, version rules, separators, quoting, channel and namespace handling, repository extensions, validator-only semantic rules |
| [cep-43-conditional-dependencies.md](cep-43-conditional-dependencies.md) | CEP 43 | `when` key and quoting rules |
| [cep-44-optional-dependency-groups.md](cep-44-optional-dependency-groups.md) | CEP 44 | `extras` key and flow-sequence syntax |
| [cep-45-simplified-variant-selection.md](cep-45-simplified-variant-selection.md) | CEP 45 | `flags` key and flow-sequence syntax |
| [supporting-ceps.md](supporting-ceps.md) | CEP 26, CEP 33, CEP 34, CEP 35, CEP 36; CEP 51, CEP 52, CEP 53 (draft) | Supporting identifier, version, artifact, and record metadata rules; draft wheel support |

## CEP sources

- CEP 26: https://github.com/conda/ceps/blob/main/cep-0026.md
- CEP 29: https://github.com/conda/ceps/blob/main/cep-0029.md
- CEP 33: https://github.com/conda/ceps/blob/main/cep-0033.md
- CEP 34: https://github.com/conda/ceps/blob/main/cep-0034.md
- CEP 35: https://github.com/conda/ceps/blob/main/cep-0035.md
- CEP 36: https://github.com/conda/ceps/blob/main/cep-0036.md
- CEP 43: https://github.com/conda/ceps/blob/main/cep-0043.md
- CEP 44: https://github.com/conda/ceps/blob/main/cep-0044.md
- CEP 45: https://github.com/conda/ceps/blob/main/cep-0045.md
- Draft CEP 51, CEP 52, CEP 53 (wheel support): https://github.com/conda/ceps/pull/145
