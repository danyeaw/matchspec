import re
from pathlib import Path

from parsimonious.grammar import Grammar
from parsimonious.nodes import Node

GRAMMAR = Grammar((Path(__file__).resolve().parents[1] / "src" / "grammar.peg").read_text())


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


def parse_package(spec: str) -> tuple[str, str | None]:
    tree = GRAMMAR["matchspec"].parse(spec)
    package = next(child for child in tree.children if child.expr_name == "package")
    name = find_node(package, "name")
    version = find_node(package, "version")
    assert name is not None
    return name.text, version.text.lstrip() if version is not None else None


def parse_name(spec: str) -> str:
    return parse_package(spec)[0]


def parse_bracket_items(spec: str) -> dict[str, str]:
    tree = GRAMMAR["matchspec"].parse(spec)
    brackets = find_node(tree, "brackets")
    assert brackets is not None
    items: dict[str, str] = {}
    for item in find_nodes(brackets, "bracket_item"):
        key = find_node(item, "key")
        value = find_node(item, "value")
        assert key is not None and value is not None
        items[key.text] = unquote(value.text)
    return items


def append_trailing(spec: str, spaces: str, comment: str) -> str:
    return f"{spec}{spaces}" + (f"#{comment}" if comment else "")
