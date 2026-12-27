import ast
import re
import urllib.parse
import warnings
from functools import lru_cache
from pathlib import Path

from parsimonious.exceptions import ParseError
from parsimonious.grammar import Grammar
from parsimonious.nodes import Node

from strategies import (
    CHANNEL_PATH_COMPONENT_RE,
    DISTRIBUTABLE_NAME_RE,
    KNOWN_PROPERTY_KEYS,
    LABEL_NAME_RE,
    MAX_BUILD_LENGTH,
    MAX_CHANNEL_COMPONENT_LENGTH,
    MAX_LABEL_LENGTH,
    MAX_NAME_LENGTH,
    MAX_VERSION_INT,
    MAX_VERSION_LENGTH,
    VIRTUAL_NAME_RE,
)

GRAMMAR = Grammar((Path(__file__).resolve().parents[1] / "src" / "grammar.peg").read_text())

COMPARISON_OPERATORS = ("==", "!=", "~=", "<=", ">=", "<", ">")
PACKAGE_EXTENSIONS = (".tar.bz2", ".conda", ".whl")
WHITESPACE_CHARS = " \t\r\n"
WHITESPACE_TABLE = str.maketrans("", "", WHITESPACE_CHARS)
BUILD_NUMBER_RE = re.compile(r"(?:(?:==|!=|<=|>=|<|>)?[0-9]+)")
EXTRA_NAME_RE = re.compile(r"[a-z0-9_.+-]{1,64}")
FLAG_ENTRY_RE = re.compile(r"[a-z0-9_*]+(?::[a-z0-9_*]+)?")
VERSION_OPERAND_RE = re.compile(r"[A-Za-z0-9._+!*-]+")
BUILD_STRING_RE = re.compile(r"[A-Za-z0-9_.+]+")
BUILD_PATTERN_RE = re.compile(r"[A-Za-z0-9_.+*]+")
GLOB_RUN_RE = re.compile(r"\*+")
GLOB_SEPARATOR_RUN_RE = re.compile(r"-?\*+-?")
STRING_LITERAL_RE = re.compile(
    r"[rRuU]?(?:'''[\s\S]*'''|\"\"\"[\s\S]*\"\"\"|'[\s\S]*'|\"[\s\S]*\")"
)


@lru_cache(maxsize=256)
def parse_matchspec(spec: str) -> Node:
    tree = GRAMMAR["matchspec"].parse(spec)
    _validate_matchspec(tree, spec)
    return tree


def _invalid_parse(spec: str) -> ParseError:
    return ParseError(spec, 0, GRAMMAR["matchspec"])


def _validate_matchspec(tree: Node, spec: str) -> None:
    _validate_package_name(tree, spec)
    _validate_artifacts(tree, spec)
    _validate_channel(tree, spec)
    version_node = find_node(tree, "version")
    if version_node is not None:
        build_suffix = _find_build_suffix(version_node)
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
    for item in _bracket_entries(brackets):
        if item.expr_name == "when_item":
            when_node = find_node(item, "string")
            assert when_node is not None
            expression = _decode_quoted(when_node.text, spec)
            _validate_when_expression(expression, spec)
            continue
        if item.expr_name == "list_item":
            key_node = find_node(item, "list_key")
            assert key_node is not None
            if key_node.text == "extras":
                _validate_flow_items(_flow_values(item, spec), EXTRA_NAME_RE, spec)
            else:
                _validate_flow_items(_flow_values(item, spec), FLAG_ENTRY_RE, spec)
            continue
        key_node = find_node(item, "key")
        value_node = find_node(item, "value")
        assert key_node is not None and value_node is not None
        key = key_node.text
        if key not in KNOWN_PROPERTY_KEYS:
            raise ParseError(spec, key_node.start, GRAMMAR["matchspec"])
        raw_value = _decode_quoted(value_node.text, spec)
        if key == "version":
            _validate_version(raw_value, spec)
        elif key == "build":
            _validate_build(raw_value, spec)
        elif key == "build_number":
            _validate_build_number(raw_value, spec)
        elif key in ("md5", "sha256"):
            _validate_checksum(key, raw_value, spec)
        elif key == "subdir":
            _validate_subdir(raw_value, spec)
        elif key == "channel":
            _validate_channel_value(raw_value, spec)


def _validate_package_name(tree: Node, spec: str) -> None:
    package_node = find_node(tree, "package")
    if package_node is None:
        return
    name_node = find_node(package_node, "name")
    if name_node is None:
        return
    _validate_name(name_node.text, True, spec)


def _glob_candidates(value: str) -> tuple[str, str, str]:
    return (
        GLOB_RUN_RE.sub("a", value),
        GLOB_RUN_RE.sub("", value),
        GLOB_SEPARATOR_RUN_RE.sub("", value),
    )


def _validate_name(name: str, allow_virtual: bool, spec: str) -> None:
    if len(name) > MAX_NAME_LENGTH or not name.isascii():
        raise _invalid_parse(spec)
    for candidate in _glob_candidates(name):
        if DISTRIBUTABLE_NAME_RE.fullmatch(candidate):
            return
        if allow_virtual and VIRTUAL_NAME_RE.fullmatch(candidate):
            return
    raise _invalid_parse(spec)


def _validate_channel(tree: Node, spec: str) -> None:
    channel_node = find_node(tree, "channel_name")
    if channel_node is None:
        return
    if (
        find_node(channel_node, "url_channel_with_subdir") is not None
        or find_node(channel_node, "url_channel") is not None
    ):
        components = [node.text for node in find_nodes(channel_node, "url_path_segment")]
        components.extend(
            node.text[1:]
            for node in find_nodes(channel_node, "url_channel_path")
            if len(node.text) > 1
        )
        check_paths = find_node(channel_node, "file_channel_base") is None
        _validate_channel_components(components, spec, check_paths)
        return
    plain_with_subdir = find_node(channel_node, "plain_channel_with_subdir")
    if plain_with_subdir is not None:
        components = [
            node.text for node in find_nodes(plain_with_subdir, "plain_channel_segment")
        ]
        _validate_channel_components(components, spec)
        return
    plain_channel = find_node(channel_node, "plain_channel_name")
    if plain_channel is not None:
        _validate_channel_components(plain_channel.text.split("/"), spec)


def _validate_channel_value(value: str, spec: str) -> None:
    check_paths = True
    if "://" in value:
        scheme, remainder = value.split("://", 1)
        check_paths = scheme.lower() != "file"
        slash = remainder.find("/")
        if slash == -1:
            components: list[str] = []
        else:
            path = remainder[slash + 1 :]
            components = path.split("/") if path else []
            if components and components[-1] == "":
                components = components[:-1]
    else:
        components = value.split("/")
    _validate_channel_components(components, spec, check_paths)


def _validate_channel_components(
    components: list[str],
    spec: str,
    check_paths: bool = True,
) -> None:
    path_components = components
    label: str | None = None
    for index, component in enumerate(components):
        if component == "label" and index + 1 < len(components):
            path_components = components[:index]
            label = "/".join(components[index + 1 :])
            break
    for component in path_components:
        if check_paths and not _valid_channel_path_component(component):
            raise _invalid_parse(spec)
    if label is not None and (
        len(label) > MAX_LABEL_LENGTH or LABEL_NAME_RE.fullmatch(label) is None
    ):
        raise _invalid_parse(spec)


def _valid_channel_path_component(component: str) -> bool:
    if len(component) > MAX_CHANNEL_COMPONENT_LENGTH:
        return False
    return any(
        CHANNEL_PATH_COMPONENT_RE.fullmatch(candidate) is not None
        for candidate in _glob_candidates(component)
    )


def _validate_artifacts(tree: Node, spec: str) -> None:
    path_node = find_node(tree, "path")
    if path_node is not None:
        url_node = find_node(path_node, "url")
        if url_node is not None and any(
            character in url_node.text for character in WHITESPACE_CHARS
        ):
            raise _invalid_parse(spec)
        basename = re.split(r"[/\\]", path_node.text)[-1]
        _validate_artifact_filename(basename, spec)
    package_node = find_node(tree, "package")
    if package_node is not None:
        text = package_node.text
        if any(character in text for character in WHITESPACE_CHARS) and text.rstrip().endswith(
            PACKAGE_EXTENSIONS
        ):
            raise _invalid_parse(spec)


def _validate_artifact_filename(basename: str, spec: str) -> None:
    if not basename.isascii() or any(
        character in basename for character in WHITESPACE_CHARS
    ):
        raise _invalid_parse(spec)
    for extension in PACKAGE_EXTENSIONS:
        if basename.endswith(extension):
            stem = basename[: -len(extension)]
            break
    else:
        raise _invalid_parse(spec)
    parts = stem.rsplit("-", 2)
    if len(parts) != 3 or not all(parts):
        raise _invalid_parse(spec)
    name, version, build = parts
    _validate_name(name, False, spec)
    _validate_version(urllib.parse.unquote(version), spec)
    _validate_build(build, spec, allow_glob=False)


def _validate_version(version: str, spec: str) -> None:
    text = normalize_version(version)
    if not text or not text.isascii():
        raise _invalid_parse(spec)
    try:
        expression = GRAMMAR["version_expression"].parse(text)
    except ParseError:
        raise _invalid_parse(spec)
    if expression.end != len(text):
        raise _invalid_parse(spec)
    for clause in find_nodes(expression, "version_clause"):
        if find_node(clause, "regex_version") is not None:
            continue
        if find_node(clause, "version_group") is not None:
            continue
        _validate_version_operand(_version_clause_operand(clause).text, spec)


def _version_clause_operand(clause: Node) -> Node:
    operand = find_node(clause, "version_operand_chars")
    if operand is None:
        operand = find_node(clause, "version_plain_chars")
    assert operand is not None
    return operand


def _validate_version_operand(term: str, spec: str) -> None:
    if not term or VERSION_OPERAND_RE.fullmatch(term) is None:
        raise _invalid_parse(spec)
    if len(term) > MAX_VERSION_LENGTH:
        raise _invalid_parse(spec)
    if term.startswith("-"):
        raise _invalid_parse(spec)
    if "~" in term or any(character in term for character in "=<>"):
        raise _invalid_parse(spec)
    if "!" in term and re.fullmatch(r"\*?[0-9]+![^!]+", term) is None:
        raise _invalid_parse(spec)
    if _exceeds_max_version_int(term):
        raise _invalid_parse(spec)
    if _has_empty_version_segment(term):
        raise _invalid_parse(spec)


def _exceeds_max_version_int(term: str) -> bool:
    maximum = str(MAX_VERSION_INT)
    for run in re.findall(r"[0-9]+", term):
        significant = run.lstrip("0")
        if len(significant) > len(maximum):
            return True
        if len(significant) == len(maximum) and significant > maximum:
            return True
    return False


def _has_empty_version_segment(term: str) -> bool:
    body = term.split("!", 1)[-1]
    parts = [body]
    if "+" in body:
        main, local = body.split("+", 1)
        if not main or not local or "+" in local:
            return True
        parts = [main, local]
    for part in parts:
        if part.endswith("_") and not part.endswith("__"):
            part = part[:-1]
        if not part or re.search(r"(^|[._-])[._-]|(^|[._-])$", part):
            return True
    return False


def _validate_build(build: str, spec: str, *, allow_glob: bool = True) -> None:
    text = build.strip()
    if not text.isascii() or "~" in text:
        raise _invalid_parse(spec)
    if text.startswith(COMPARISON_OPERATORS):
        raise _invalid_parse(spec)
    if text.startswith("="):
        text = text[1:]
        if text.startswith(COMPARISON_OPERATORS):
            raise _invalid_parse(spec)
    pattern = BUILD_PATTERN_RE if allow_glob else BUILD_STRING_RE
    if pattern.fullmatch(text) is None:
        raise _invalid_parse(spec)
    if len(text) > MAX_BUILD_LENGTH:
        raise _invalid_parse(spec)


def _validate_build_number(value: str, spec: str) -> None:
    if BUILD_NUMBER_RE.fullmatch(value.strip()) is None:
        raise _invalid_parse(spec)


def _validate_checksum(key: str, value: str, spec: str) -> None:
    text = value.strip()
    maximum_length = 32 if key == "md5" else 64
    if len(text) > maximum_length or re.fullmatch(r"[0-9a-fA-F*]+", text) is None:
        raise _invalid_parse(spec)


def _validate_subdir(value: str, spec: str) -> None:
    text = value.strip()
    if any(character in text for character in "<>~!"):
        raise _invalid_parse(spec)
    if text.startswith("="):
        text = text[1:]
        if not text or text.startswith("="):
            raise _invalid_parse(spec)


def _validate_flow_items(
    values: list[str] | str,
    pattern: re.Pattern[str],
    spec: str,
) -> None:
    entries = values if isinstance(values, list) else [values]
    for entry in entries:
        if pattern.fullmatch(entry) is None:
            raise _invalid_parse(spec)


def _validate_when_expression(expression: str, spec: str) -> None:
    end = _parse_when_or(expression, _skip_when_ws(expression, 0), spec)
    if _skip_when_ws(expression, end) != len(expression):
        raise _invalid_parse(spec)


def _parse_when_or(expression: str, pos: int, spec: str) -> int:
    pos = _parse_when_and(expression, pos, spec)
    while True:
        next_pos = _match_when_operator(expression, pos, "or")
        if next_pos is None:
            return pos
        pos = _parse_when_and(expression, next_pos, spec)


def _parse_when_and(expression: str, pos: int, spec: str) -> int:
    pos = _parse_when_atom(expression, pos, spec)
    while True:
        next_pos = _match_when_operator(expression, pos, "and")
        if next_pos is None:
            return pos
        pos = _parse_when_atom(expression, next_pos, spec)


def _parse_when_atom(expression: str, pos: int, spec: str) -> int:
    pos = _skip_when_ws(expression, pos)
    if (
        pos >= len(expression)
        or _starts_when_operator(expression, pos, "and")
        or _starts_when_operator(expression, pos, "or")
    ):
        raise _invalid_parse(spec)
    if expression[pos] == "(":
        pos = _parse_when_or(expression, _skip_when_ws(expression, pos + 1), spec)
        pos = _skip_when_ws(expression, pos)
        if pos >= len(expression) or expression[pos] != ")":
            raise _invalid_parse(spec)
        return pos + 1
    return _scan_when_leaf(expression, pos, spec)


def _starts_when_operator(expression: str, pos: int, keyword: str) -> bool:
    if not expression.startswith(keyword, pos):
        return False
    end = pos + len(keyword)
    return end < len(expression) and expression[end].isspace()


def _match_when_operator(expression: str, pos: int, keyword: str) -> int | None:
    keyword_pos = _skip_when_ws(expression, pos)
    if keyword_pos == pos or not expression.startswith(keyword, keyword_pos):
        return None
    end = keyword_pos + len(keyword)
    if end < len(expression) and (
        expression[end].isalnum() or expression[end] == "_"
    ):
        return None
    next_pos = _skip_when_ws(expression, end)
    if next_pos == end:
        return None
    return next_pos


def _scan_when_leaf(expression: str, pos: int, spec: str) -> int:
    start = pos
    bracket_depth = 0
    quote: str | None = None
    while pos < len(expression):
        char = expression[pos]
        if quote is not None:
            if char == "\\":
                pos += 2
                continue
            if char == quote:
                quote = None
            pos += 1
            continue
        if char in "'\"":
            quote = char
            pos += 1
            continue
        if char == "[":
            bracket_depth += 1
            pos += 1
            continue
        if char == "]":
            if bracket_depth == 0:
                break
            bracket_depth -= 1
            pos += 1
            continue
        if bracket_depth == 0:
            if char in "()":
                break
            if char.isspace():
                if (
                    _match_when_operator(expression, pos, "and") is not None
                    or _match_when_operator(expression, pos, "or") is not None
                ):
                    break
                pos = _skip_when_ws(expression, pos)
                continue
        pos += 1
    leaf = expression[start:pos].strip()
    if not leaf:
        raise _invalid_parse(spec)
    _validate_when_leaf(leaf, spec)
    return pos


def _skip_when_ws(expression: str, pos: int) -> int:
    while pos < len(expression) and expression[pos].isspace():
        pos += 1
    return pos


def _validate_when_leaf(leaf: str, spec: str) -> None:
    try:
        tree = GRAMMAR["matchspec"].parse(leaf)
    except ParseError:
        raise _invalid_parse(spec)
    if (
        find_node(tree, "path") is not None
        or find_node(tree, "channel_package") is not None
        or find_node(tree, "legacy_track_feature") is not None
        or find_node(tree, "comment") is not None
    ):
        raise _invalid_parse(spec)
    package = find_node(tree, "package")
    if package is None:
        raise _invalid_parse(spec)
    brackets = find_node(tree, "brackets")
    if brackets is not None and _bracket_entry(brackets, "when_item") is not None:
        raise _invalid_parse(spec)
    if brackets is None and (
        any(char.isspace() for char in leaf)
        or find_node(package, "build_value") is not None
    ):
        raise _invalid_parse(spec)
    _validate_matchspec(tree, spec)


def _flow_values(item: Node, spec: str) -> list[str] | str:
    values = [
        _decode_quoted(node.text, spec)
        for node in find_nodes(item, "flow_string")
    ]
    if find_node(item, "flow_sequence") is None:
        return values[0]
    return values


def _find_build_suffix(version: Node) -> Node | None:
    for name in ("build_suffix", "equals_build_suffix", "spaced_build_suffix"):
        node = find_node(version, name)
        if node is not None:
            return node
    return None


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


def is_quoted(text: str) -> bool:
    return STRING_LITERAL_RE.fullmatch(text) is not None


def unquote(text: str) -> str:
    if is_quoted(text):
        return _decode_string_literal(text)
    return text


def _decode_string_literal(text: str) -> str:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            value = ast.literal_eval(text)
    except Warning as error:
        raise SyntaxError(str(error)) from error
    if not isinstance(value, str):
        raise ValueError(text)
    return value


def _decode_quoted(text: str, spec: str) -> str:
    try:
        return unquote(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise _invalid_parse(spec)


def parse_version(spec: str) -> str | None:
    package = _parse_package_node(spec)
    version = find_node(package, "version")
    if version is None:
        return None
    build_suffix = _find_build_suffix(version)
    end = build_suffix.start if build_suffix is not None else version.end
    return normalize_version(version.full_text[version.start:end])


def normalize_version(version: str) -> str:
    text = version.strip(WHITESPACE_CHARS)
    try:
        tree = GRAMMAR["version_expression"].parse(text)
    except ParseError:
        return text
    return _version_text(tree)


def _version_text(node: Node) -> str:
    if node.expr_name == "regex_version":
        return node.text
    if not node.children:
        return node.text.translate(WHITESPACE_TABLE)
    return "".join(_version_text(child) for child in node.children)


def parse_package(spec: str) -> tuple[str, str | None]:
    package = _parse_package_node(spec)
    name = find_node(package, "name")
    assert name is not None
    return name.text, parse_version(spec)


def parse_build(spec: str) -> str | None:
    tree = parse_matchspec(spec)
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
            return unquote(value.text)
    return None


def _parse_package_node(spec: str) -> Node:
    tree = parse_matchspec(spec)
    package = find_node(tree, "package")
    assert package is not None
    return package


def parse_name(spec: str) -> str:
    return parse_package(spec)[0]


def parse_channel(spec: str) -> str | None:
    tree = parse_matchspec(spec)
    channel_name = find_node(tree, "channel_name")
    return channel_name.text if channel_name is not None else None


def parse_subdir(spec: str) -> str | None:
    tree = parse_matchspec(spec)
    subdir = find_node(tree, "subdir")
    return subdir.text if subdir is not None else None


def parse_bracket_items(spec: str) -> dict[str, str | list[str]]:
    tree = parse_matchspec(spec)
    brackets = find_node(tree, "brackets")
    assert brackets is not None
    items: dict[str, str | list[str]] = {}
    for item in _bracket_entries(brackets):
        if item.expr_name == "when_item":
            when_node = find_node(item, "string")
            assert when_node is not None
            items["when"] = _decode_quoted(when_node.text, spec)
            continue
        if item.expr_name == "list_item":
            key_node = find_node(item, "list_key")
            assert key_node is not None
            items[key_node.text] = _flow_values(item, spec)
            continue
        key = find_node(item, "key")
        value = find_node(item, "value")
        assert key is not None and value is not None
        decoded = unquote(value.text)
        items[key.text] = normalize_version(decoded) if key.text == "version" else decoded
    return items


def _bracket_entries(brackets: Node) -> list[Node]:
    entries: list[Node] = []
    for entry in find_nodes(brackets, "bracket_entry"):
        for name in ("when_item", "list_item", "bracket_item"):
            item = find_node(entry, name)
            if item is not None:
                entries.append(item)
                break
    return entries


def _bracket_entry(brackets: Node, name: str) -> Node | None:
    for entry in _bracket_entries(brackets):
        if entry.expr_name == name:
            return entry
    return None


def _bracket_list_value(spec: str, key: str) -> list[str] | str | None:
    tree = parse_matchspec(spec)
    brackets = find_node(tree, "brackets")
    if brackets is None:
        return None
    for entry in _bracket_entries(brackets):
        if entry.expr_name != "list_item":
            continue
        key_node = find_node(entry, "list_key")
        if key_node is not None and key_node.text == key:
            return _flow_values(entry, spec)
    return None


def parse_when(spec: str) -> str | None:
    tree = parse_matchspec(spec)
    brackets = find_node(tree, "brackets")
    if brackets is None:
        return None
    item = _bracket_entry(brackets, "when_item")
    if item is None:
        return None
    when_node = find_node(item, "string")
    assert when_node is not None
    return _decode_quoted(when_node.text, spec)


def parse_extras(spec: str) -> list[str] | str | None:
    return _bracket_list_value(spec, "extras")


def parse_flags(spec: str) -> list[str] | str | None:
    return _bracket_list_value(spec, "flags")


def parse_url(spec: str) -> str:
    tree = parse_matchspec(spec)
    url = find_node(tree, "url")
    assert url is not None
    return url.text


def parse_path(spec: str) -> str:
    tree = parse_matchspec(spec)
    path = find_node(tree, "path")
    assert path is not None
    return path.text


def parse_legacy_track_feature(spec: str) -> str | None:
    tree = parse_matchspec(spec)
    legacy = find_node(tree, "legacy_track_feature")
    if legacy is None:
        return None
    name = find_node(legacy, "name")
    assert name is not None
    return name.text


def append_trailing(spec: str, spaces: str, comment: str) -> str:
    return f"{spec}{spaces}" + (f"#{comment}" if comment else "")
