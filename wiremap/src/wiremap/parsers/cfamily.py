import re

from ..models import ImportItem
from .treesitter import Extract, field, parser, text, walk


class CFamily(Extract):
    def extract(self, node, owner):
        t = node.type
        if t == "preproc_include":
            path = field(node, "path")
            if path and path.type in ("string_literal", "system_lib_string"):
                self.result.imports.append(ImportItem(text(path)[1:-1], line=node.start_point.row + 1))
        elif t in ("class_specifier", "struct_specifier", "enum_specifier", "namespace_definition"):
            name = text(field(node, "name"))
            if name:
                return self.define(node, owner, name, t.split("_")[0], not field(node, "body"))
        elif t == "type_definition":
            name = text(field(node, "declarator"))
            if name.isidentifier():
                self.define(node, owner, name, "typedef")
        elif t in ("function_definition", "declaration", "field_declaration"):
            decl = field(node, "declarator")
            while decl and decl.type in ("pointer_declarator", "reference_declarator"):
                decl = field(decl, "declarator") or decl.named_children[-1]
            if decl and decl.type == "function_declarator":
                name = text(field(decl, "declarator"))
                if re.fullmatch(r"(?:\w+::)*~?\w+", name):
                    method = "::" in name or (owner is not None and
                              self.result.symbols[owner].kind in ("class", "struct"))
                    return self.define(node, owner, name, "method" if method else "function",
                                       t != "function_definition")
        elif t == "base_class_clause":
            for child in node.named_children:
                self.reference(child, owner, "inherits")
        elif t == "call_expression":
            self.reference(field(node, "function"), owner)
        return owner


def errors(root):
    return sum(n.is_error or n.is_missing for n in walk(root))


def parse(source, lang, header=False):
    root = parser(lang).parse(source).root_node
    if header and (root.has_error or re.search(rb"\b(class|template|namespace|public|private)\b|::", source)):
        cpp = parser("cpp").parse(source).root_node
        if errors(cpp) <= errors(root):
            root = cpp
    return CFamily(root, "::").result
