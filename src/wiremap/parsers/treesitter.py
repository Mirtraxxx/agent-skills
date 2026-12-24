from functools import lru_cache
from importlib import import_module

from tree_sitter import Language, Parser

from ..models import ParseResult, RefItem, SymbolDef


@lru_cache(maxsize=5)
def parser(lang):
    ts = lang in ("typescript", "tsx")
    module = import_module("tree_sitter_" + ("typescript" if ts else lang))
    factory = getattr(module, "language_" + lang if ts else "language")
    return Parser(Language(factory()))


def field(node, name):
    return node.child_by_field_name(name)


def text(node):
    return node.text.decode("utf8", "replace") if node else ""


def walk(node):
    yield node
    for child in node.named_children:
        yield from walk(child)


class Extract:
    def __init__(self, root, separator):
        self.result = ParseResult(failed=root.has_error)
        self.sep = separator
        self.visit(root, None)

    def visit(self, node, owner):
        owner = self.extract(node, owner)
        for child in node.named_children:
            self.visit(child, owner)

    def define(self, node, owner, name, kind, declaration=False):
        symbols = self.result.symbols
        qualified = name
        if owner is not None:
            qualified = symbols[owner].qualified + self.sep + name
        symbols.append(SymbolDef(name.split(self.sep)[-1], qualified, kind,
                                 node.start_point.row + 1, node.end_point.row + 1, declaration))
        return len(symbols) - 1

    def reference(self, node, owner, kind="call"):
        if node is None:
            return
        if node.type in ("member_expression", "field_expression", "qualified_identifier"):
            name = text(field(node, "property") or field(node, "field") or field(node, "name"))
            obj = field(node, "object") or field(node, "argument") or field(node, "scope")
            qualifier = text(obj) if obj and obj.type in (
                "identifier", "namespace_identifier", "type_identifier", "this") else "?"
        elif node.type in ("identifier", "type_identifier", "field_identifier"):
            name, qualifier = text(node), ""
        else:
            return
        if name.isidentifier():
            self.result.refs.append(RefItem(name, qualifier, owner, node.start_point.row + 1, kind))
