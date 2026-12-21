import re
from pathlib import Path

from parsimonious.exceptions import ParseError
from parsimonious.grammar import Grammar
from parsimonious.nodes import Node

from strategies import KNOWN_PROPERTY_KEYS

GRAMMAR = Grammar((Path(__file__).resolve().parents[1] / "src" / "grammar.peg").read_text())

COMPARISON_OPERATORS = ("==", "!=", "~=", "<=", ">=", "<", ">")
VERSION_OPERATOR_PREFIXES = ("==", "~=", "!=", "<=", ">=", "<", ">", "=")


def parse_matchspec(spec: str) -> Node:
    tree = GRAMMAR["matchspec"].parse(spec)
    _validate_matchspec(tree, spec)
    return tree


def _invalid_parse(spec: str) -> ParseError:
    return ParseError(spec, 0, GRAMMAR["matchspec"])


def _validate_matchspec(tree: Node, spec: str) -> None:
    version_node = find_node(tree, "version")
    if version_node is not None:
        build_suffix = find_node(version_node, "build_suffix")
        end = build_suffix.start if build_suffix is not None else version_node.end
        raw_version = version_node.full_text[version_node.start:end].lstrip()
        _validate_version(raw_version, spec)
        if build_suffix is not None:
            build_value = find_node(build_suffix, "build_value")
            if build_value is not None:
                build = "".join(
                    node.text for node in find_nodes(build_value, "field_atom")
                )
                _validate_build(build, spec)
    brackets = find_node(tree, "brackets")
    if brackets is None:
        return
    for item in find_nodes(brackets, "bracket_item"):
        key_node = find_node(item, "key")
        value_node = find_node(item, "value")
        separator_node = find_node(item, "bracket_separator")
        assert key_node is not None and value_node is not None
        key = key_node.text
        if key not in KNOWN_PROPERTY_KEYS:
            raise ParseError(spec, key_node.start, GRAMMAR["matchspec"])
        if key not in ("version", "build"):
            continue
        raw_value = unquote(value_node.text)
        if separator_node is not None and separator_node.text != "=":
            raw_value = f"{separator_node.text}{raw_value}"
        if key == "version":
            _validate_version(raw_value, spec)
        else:
            _validate_build(raw_value, spec)


def _validate_version(version: str, spec: str) -> None:
    text = version.strip()
    if not text or not text.isascii():
        raise _invalid_parse(spec)
    _validate_parentheses(text, spec)
    for term in _split_version_terms(text):
        _validate_version_term(term.strip(), spec)


def _validate_parentheses(text: str, spec: str) -> None:
    depth = 0
    for character in text:
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                raise _invalid_parse(spec)
    if depth != 0:
        raise _invalid_parse(spec)


def _split_version_terms(text: str) -> list[str]:
    terms: list[str] = []
    start = 0
    depth = 0
    for index, character in enumerate(text):
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        elif character in ",|" and depth == 0:
            terms.append(text[start:index])
            start = index + 1
    terms.append(text[start:])
    return terms


def _validate_version_term(term: str, spec: str) -> None:
    if not term:
        raise _invalid_parse(spec)
    operator = ""
    for prefix in VERSION_OPERATOR_PREFIXES:
        if term.startswith(prefix):
            operator = prefix
            term = term[len(prefix):].lstrip()
            break
    if not term:
        raise _invalid_parse(spec)
    if operator == "~=" and "*" in term:
        raise _invalid_parse(spec)
    if term.startswith("-"):
        raise _invalid_parse(spec)
    if "~" in term or any(character in term for character in "=<>"):
        raise _invalid_parse(spec)
    if "!" in term and re.fullmatch(r"\*?[0-9]+![^!]+", term) is None:
        raise _invalid_parse(spec)


def _validate_build(build: str, spec: str) -> None:
    text = build.strip()
    if not text.isascii() or "~" in text:
        raise _invalid_parse(spec)
    if text.startswith(COMPARISON_OPERATORS):
        raise _invalid_parse(spec)
    if text.startswith("="):
        text = text[1:]
        if text.startswith(COMPARISON_OPERATORS):
            raise _invalid_parse(spec)


def find_node(node: Node, expr_name: str) -> Node | None:
    if node.expr_name == expr_name:
        return node
    for child in node.children:
        found = find_node(child, expr_name)
        if found is not None:
            return found
    return None


def find_nodes(node: Node, expr_name: str) -> list[Node]:
    if node.expr_name == expr_name:
        return [node]
    nodes: list[Node] = []
    for child in node.children:
        nodes.extend(find_nodes(child, expr_name))
    return nodes


def unquote(text: str) -> str:
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return re.sub(r"\\(.)", r"\1", text[1:-1])
    return text


def parse_version(spec: str) -> str | None:
    package = _parse_package_node(spec)
    version = find_node(package, "version")
    if version is None:
        return None
    build_suffix = find_node(version, "build_suffix")
    end = build_suffix.start if build_suffix is not None else version.end
    return version.full_text[version.start:end].lstrip()


def parse_package(spec: str) -> tuple[str, str | None]:
    package = _parse_package_node(spec)
    name = find_node(package, "name")
    assert name is not None
    return name.text, parse_version(spec)


def parse_build(spec: str) -> str | None:
    tree = GRAMMAR["matchspec"].parse(spec)
    package = find_node(tree, "package")
    assert package is not None
    build_value = find_node(package, "build_value")
    if build_value is not None:
        return "".join(node.text for node in find_nodes(build_value, "field_atom"))
    brackets = find_node(tree, "brackets")
    if brackets is None:
        return None
    for item in find_nodes(brackets, "bracket_item"):
        key = find_node(item, "key")
        value = find_node(item, "value")
        if key is not None and key.text == "build" and value is not None:
            return _bracket_value(item, value)
    return None


def _bracket_value(item: Node, value: Node) -> str:
    text = unquote(value.text)
    separator = find_node(item, "bracket_separator")
    if separator is not None and separator.text != "=":
        return f"{separator.text}{text}"
    return text


def _parse_package_node(spec: str) -> Node:
    tree = GRAMMAR["matchspec"].parse(spec)
    package = find_node(tree, "package")
    assert package is not None
    return package


def parse_name(spec: str) -> str:
    return parse_package(spec)[0]


def parse_channel(spec: str) -> str | None:
    tree = GRAMMAR["matchspec"].parse(spec)
    channel_name = find_node(tree, "channel_name")
    return channel_name.text if channel_name is not None else None


def parse_bracket_items(spec: str) -> dict[str, str]:
    tree = GRAMMAR["matchspec"].parse(spec)
    brackets = find_node(tree, "brackets")
    assert brackets is not None
    items: dict[str, str] = {}
    for item in find_nodes(brackets, "bracket_item"):
        key = find_node(item, "key")
        value = find_node(item, "value")
        assert key is not None and value is not None
        items[key.text] = _bracket_value(item, value)
    return items


def parse_url(spec: str) -> str:
    tree = GRAMMAR["matchspec"].parse(spec)
    url = find_node(tree, "url")
    assert url is not None
    return url.text


def parse_path(spec: str) -> str:
    tree = GRAMMAR["matchspec"].parse(spec)
    path = find_node(tree, "path")
    assert path is not None
    return path.text


def parse_legacy_track_feature(spec: str) -> str | None:
    tree = GRAMMAR["matchspec"].parse(spec)
    legacy = find_node(tree, "legacy_track_feature")
    if legacy is None:
        return None
    name = find_node(legacy, "name")
    assert name is not None
    return name.text


def append_trailing(spec: str, spaces: str, comment: str) -> str:
    return f"{spec}{spaces}" + (f"#{comment}" if comment else "")
