import ast
import warnings

from ..models import ImportItem, ParseResult, RefItem, SymbolDef


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return dotted(node.value) + "." + node.attr
    return "?"


class Extract(ast.NodeVisitor):
    def __init__(self):
        self.result = ParseResult()
        self.owner = None

    def define(self, node, name, kind):
        symbols = self.result.symbols
        prefix = ""
        if self.owner is not None:
            parent = symbols[self.owner]
            prefix = parent.qualified + "."
            if parent.kind == "class" and kind == "function":
                kind = "method"
        symbols.append(SymbolDef(name, prefix + name, kind, node.lineno, node.end_lineno))
        return len(symbols) - 1

    def visit_FunctionDef(self, node):
        previous = self.owner
        self.owner = self.define(node, node.name, "class" if isinstance(node, ast.ClassDef)
                                 else "function")
        for base in getattr(node, "bases", []):
            self.reference(base, "inherits")
        self.generic_visit(node)
        self.owner = previous

    visit_AsyncFunctionDef = visit_ClassDef = visit_FunctionDef

    def visit_Assign(self, node):
        if self.owner is None:
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                if isinstance(target, ast.Name):
                    self.define(node, target.id, "constant" if target.id.isupper() else "variable")
        self.generic_visit(node)

    visit_AnnAssign = visit_Assign

    def reference(self, node, kind):
        qualifier, _, name = dotted(node).rpartition(".")
        if name != "?":
            self.result.refs.append(RefItem(name, qualifier, self.owner, node.lineno, kind))

    def type_reference(self, node, kind):
        if isinstance(node, ast.Tuple):
            for item in node.elts:
                self.type_reference(item, kind)
        elif isinstance(node, (ast.Name, ast.Attribute)):
            self.reference(node, kind)

    def visit_ExceptHandler(self, node):
        self.type_reference(node.type, "except")
        self.generic_visit(node)

    def visit_Raise(self, node):
        if isinstance(node.exc, (ast.Name, ast.Attribute)):
            self.reference(node.exc, "raise")
        self.generic_visit(node)

    def visit_Call(self, node):
        self.reference(node.func, "call")
        name = dotted(node.func).rpartition(".")[2]
        if name in ("raises", "assertRaises") and node.args:
            self.type_reference(node.args[0], "type_ref")
        elif name in ("isinstance", "issubclass") and len(node.args) >= 2:
            self.type_reference(node.args[1], "type_ref")
        self.generic_visit(node)

    def visit_Import(self, node):
        for item in node.names:
            if isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                imp = ImportItem(module, item.name, item.asname or item.name, node.lineno)
            else:
                imp = ImportItem(item.name, "", item.asname or item.name.split(".")[0], node.lineno)
            self.result.imports.append(imp)

    visit_ImportFrom = visit_Import


def parse(source):
    visitor = Extract()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        visitor.visit(ast.parse(source))
    return visitor.result
