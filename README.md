# MatchSpec

A conda MatchSpec parser implementation.

## Grammar

The MatchSpec design is based on a grammar that is located at src/grammar.peg. The grammar format is compatible with the parsimonious library.

## Tests

The grammar and the parser are tested using property-based tests with pytest and hypothesis.
