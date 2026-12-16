"""Find classes and functions, with line numbers, using Tree-sitter."""
from pathlib import Path

import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Parser

LANGUAGES = {
    ".java": Language(tree_sitter_java.language()),
    ".py": Language(tree_sitter_python.language()),
    ".js": Language(tree_sitter_javascript.language()),
    ".jsx": Language(tree_sitter_javascript.language()),
    ".ts": Language(tree_sitter_typescript.language_typescript()),
    ".tsx": Language(tree_sitter_typescript.language_tsx()),
}
KINDS = {
    "class_declaration": "class", "class_definition": "class",
    "interface_declaration": "interface", "enum_declaration": "enum",
    "record_declaration": "record", "function_declaration": "function",
    "function_definition": "function", "method_declaration": "method",
    "method_definition": "method", "constructor_declaration": "constructor",
}


def extract(path: str, data: bytes) -> list[dict]:
    language = LANGUAGES.get(Path(path).suffix.lower())
    if language is None:
        return []
    found = []
    stack = [Parser(language).parse(data).root_node]
    while stack:  # a loop, so deeply nested files can't overflow recursion
        node = stack.pop()
        stack.extend(reversed(node.children))
        kind = KINDS.get(node.type)
        # const handleClick = () => {}
        if node.type == "variable_declarator":
            value = node.child_by_field_name("value")
            if value is not None and value.type in ("arrow_function", "function_expression"):
                kind = "function"
        name = node.child_by_field_name("name")
        if kind and name is not None:
            found.append({"name": name.text.decode(errors="replace"), "kind": kind,
                          "start": node.start_point[0] + 1, "end": node.end_point[0] + 1})
    return found
