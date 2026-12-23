"""The audit `repeated_functions`: each Python function whose body equals the body of another function, whatever names the two give their arguments, their locals, and the constants of one value, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import copy
from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Set, Tuple

from .findings import Finding
from .files import relative_name
from .python_code import FUNCTION_NODES, nodes_of, parse_python
from .python_scopes import local_names

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "repeated_functions"

# A body with fewer nodes is too small to be worth a shared function, such as one that returns an attribute.
MIN_BODY_NODES = 10

# HELPERS ---------------------------------------------------------------- #


def body_without_docstring(node: ast.AST) -> List[ast.stmt]:
    """Give the statements of a function without its docstring."""
    body = list(node.body)
    first = body[0] if body else None
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return body[1:]
    return body


def constant_values(tree: ast.Module) -> Dict[str, str]:
    """Give the value, as a dump, of each name that a file assigns at its top level."""
    found: Dict[str, str] = {}
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
        found.update({target.id: ast.dump(node.value) for target in targets if isinstance(target, ast.Name)})
    return found


class NamesLeftOut(ast.NodeTransformer):
    """Rewrite each local name to its number in the order of use, each constant of the file to its value, and each stated type to none, so that two bodies that differ only in these dump the same."""

    def __init__(self, names: Set[str], constants: Mapping[str, str]) -> None:
        self.names = names
        self.constants = constants
        self.numbers: Dict[str, int] = {}

    def named(self, name: str) -> str:
        """Give what stands for a name in the dump."""
        if name in self.names:
            return str(self.numbers.setdefault(name, len(self.numbers)))
        return self.constants.get(name, name)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        """Rewrite a name."""
        return ast.Name(id=self.named(node.id), ctx=node.ctx)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        """Rewrite an argument of an inner function."""
        return ast.arg(arg=self.named(node.arg), annotation=None)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> ast.AST:
        """Rewrite the name that a handler gives its error."""
        self.generic_visit(node)
        return ast.ExceptHandler(type=node.type, name=self.named(node.name) if node.name else None, body=node.body)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
        """Read an assignment that states a type as one that states none."""
        self.generic_visit(node)
        return ast.Assign(targets=[node.target], value=node.value) if node.value is not None else node


def body_fingerprint(node: ast.AST, constants: Mapping[str, str]) -> Tuple[str, int]:
    """Give the dump of a function's body without its docstring and what its writer named, and the number of nodes of the body."""
    names = NamesLeftOut(local_names(node), constants)
    body = body_without_docstring(node)
    size = sum(1 for statement in body for _ in ast.walk(statement))
    return "\n".join(ast.dump(names.visit(copy.deepcopy(statement))) for statement in body), size


def function_fingerprints(path: Path) -> List[Tuple[str, int, str]]:
    """List the name, line, and body dump of each function of a Python file whose body is large enough."""
    tree = parse_python(path)
    constants = constant_values(tree)
    found = []
    for node in nodes_of(tree):
        if isinstance(node, FUNCTION_NODES):
            dump, size = body_fingerprint(node, constants)
            if size >= MIN_BODY_NODES:
                found.append((node.name, node.lineno, dump))
    return found

# CORE - REPEATED FUNCTIONS ---------------------------------------------------------------- #


def repeated_function_findings(files: Sequence[Path], folder: Path, others: Sequence[Path] = (), others_folder: Path = Path(), others_prefix: str = "") -> List[Finding]:
    """Report each function of the files whose body equals that of another function, among the files and the others (more files, shown after the prefix and relative to their own folder), with each path relative to the folder."""
    labels: Dict[Path, str] = {Path(path): relative_name(folder, path) for path in files}
    for path in others:
        labels.setdefault(Path(path), others_prefix + relative_name(others_folder, path))
    functions = {path: function_fingerprints(path) for path in labels}
    places_by_body: Dict[str, List[Tuple[Path, str, int]]] = {}
    for path, found in functions.items():
        for name, number, dump in found:
            places_by_body.setdefault(dump, []).append((path, name, number))
    findings: List[Finding] = []
    for path in map(Path, files):
        for name, number, dump in functions[path]:
            twin = next((place for place in places_by_body[dump] if place != (path, name, number)), None)
            if twin is not None:
                findings.append(Finding(AUDIT_NAME, labels[path], number, f"the function {name} has the same body as {twin[1]} of {labels[twin[0]]}"))
    return findings
