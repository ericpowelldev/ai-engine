"""The audit `repeated_functions`: each Python function whose body equals the body of a function in another file, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "repeated_functions"
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)

# A body with fewer nodes is too small to be worth a shared function, such as one that returns a constant.
MIN_BODY_NODES = 20
LOCAL_NAME = "_"

# HELPERS ---------------------------------------------------------------- #


def read_text(path: Path) -> str:
    """Read a file as text, giving an empty text when it cannot be read."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def body_without_docstring(node: ast.AST) -> List[ast.stmt]:
    """Give the statements of a function without its docstring."""
    body = list(node.body)
    first = body[0] if body else None
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return body[1:]
    return body


def local_names(node: ast.AST) -> Set[str]:
    """Give the names that a function makes local: its arguments and each name it assigns."""
    names = {argument.arg for argument in ast.walk(node.args) if isinstance(argument, ast.arg)}
    names.update(item.id for item in ast.walk(node) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store))
    return names


class LocalNamesLeftOut(ast.NodeTransformer):
    """Rewrite each local name to one name, so that two bodies that differ only in the names of their locals dump the same."""

    def __init__(self, names: Set[str]) -> None:
        self.names = names

    def visit_Name(self, node: ast.Name) -> ast.AST:
        """Rename a local name."""
        return ast.copy_location(ast.Name(id=LOCAL_NAME if node.id in self.names else node.id, ctx=node.ctx), node)


def body_fingerprint(node: ast.AST) -> Tuple[str, int]:
    """Give the dump of a function's body, without its docstring and the names of its locals, and the number of nodes of the body."""
    names = local_names(node)
    statements = [LocalNamesLeftOut(names).visit(statement) for statement in body_without_docstring(node)]
    size = sum(1 for statement in statements for _ in ast.walk(statement))
    return "\n".join(ast.dump(statement) for statement in statements), size


def function_fingerprints(path: Path) -> List[Tuple[str, int, str]]:
    """List the name, line, and body dump of each function of a Python file whose body is large enough."""
    try:
        tree = ast.parse(read_text(path))
    except (SyntaxError, ValueError):
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, FUNCTION_NODES):
            dump, size = body_fingerprint(node)
            if size >= MIN_BODY_NODES:
                found.append((node.name, node.lineno, dump))
    return found


# CORE - REPEATED FUNCTIONS ---------------------------------------------------------------- #


def repeated_function_findings(files: Sequence[Path], folder: Path, others: Sequence[Path] = (), others_folder: Path = Path(), others_prefix: str = "") -> List[Finding]:
    """Report each function of the files whose body equals that of a function in another file, among the files and the others (more files, shown after the prefix and relative to their own folder), with each path relative to the folder."""
    labels: Dict[Path, str] = {Path(path): relative_name(folder, path) for path in files}
    for path in others:
        labels.setdefault(Path(path), others_prefix + relative_name(others_folder, path))
    functions = {path: function_fingerprints(path) for path in labels}
    places_by_body: Dict[str, List[Tuple[Path, int]]] = {}
    for path, found in functions.items():
        for _name, number, dump in found:
            places_by_body.setdefault(dump, []).append((path, number))
    findings: List[Finding] = []
    for path in map(Path, files):
        for name, number, dump in functions[path]:
            twin = next(((other, line) for other, line in places_by_body[dump] if other != path), None)
            if twin is not None:
                findings.append(Finding(AUDIT_NAME, labels[path], number, f"the function {name} has the same body as {labels[twin[0]]}:{twin[1]}"))
    return findings
