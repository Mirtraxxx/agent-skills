from ..models import ImportItem
from .treesitter import Extract, field, parser, text, walk

KINDS = {
    "function_declaration": "function", "generator_function_declaration": "function",
    "class_declaration": "class", "method_definition": "method",
    "interface_declaration": "interface", "type_alias_declaration": "type",
    "function_signature": "function", "method_signature": "method",
}


class JavaScript(Extract):
    def extract(self, node, owner):
        t = node.type
        name = text(field(node, "name"))
        if t in KINDS and name.isidentifier():
            return self.define(node, owner, name, KINDS[t], t.endswith("signature"))
        if t == "variable_declarator" and name.isidentifier():
            value = field(node, "value")
            if value and value.type in ("arrow_function", "function_expression", "generator_function"):
                return self.define(node, owner, name, "function")
        if t in ("call_expression", "new_expression"):
            self.reference(field(node, "function") or field(node, "constructor"), owner)
        elif t in ("extends_clause", "extends_type_clause", "class_heritage"):
            for child in node.named_children:
                self.reference(child, owner, "inherits")
        elif t in ("import_statement", "export_statement"):
            module = text(field(node, "source"))[1:-1]
            items = self.result.imports
            start = len(items)
            for clause in node.named_children:
                if clause.type not in ("import_clause", "export_clause"):
                    continue
                for item in walk(clause):
                    if item.type in ("import_specifier", "export_specifier"):
                        original = text(field(item, "name"))
                        alias = text(field(item, "alias")) or original
                    elif item.type == "namespace_import":
                        original, alias = "", text(item.named_children[-1])
                    elif item.type == "identifier" and item.parent == clause:
                        original, alias = "default", text(item)
                    else:
                        continue
                    items.append(ImportItem(module, original, alias, item.start_point.row + 1))
            if module and len(items) == start:
                items.append(ImportItem(module, line=node.start_point.row + 1))
            if t == "export_statement" and any(c.type == "default" for c in node.children):
                decl = field(node, "declaration")
                original = text(field(decl, "name") if decl else field(node, "value"))
                if original.isidentifier():
                    items.append(ImportItem("", original, "default", node.start_point.row + 1))
        return owner


def parse(source, lang):
    return JavaScript(parser(lang).parse(source).root_node, ".").result
