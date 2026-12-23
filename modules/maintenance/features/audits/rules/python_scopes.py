"""What the names of Python code stand for, by file and by function: the scopes of a file, the values assigned there, and what imports and parameters bind."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Dict, Iterator, List, Sequence, Set

from .python_code import FUNCTION_NODES, PYTHON_SUFFIX, assigned_expressions, loaded_path_pieces, named_constants, nodes_of, parse_python

# HELPERS ---------------------------------------------------------------- #


def shared_constants(files: Sequence[Path]) -> Dict[str, Any]:
    """Give the value of each constant of some files, a name in capitals, leaving out one that two files give different values."""
    found: Dict[str, Any] = {}
    clashing = set()
    for path in files:
        for name, value in named_constants(parse_python(path)).items():
            if not name.isupper():
                continue
            if name in found and found[name] != value:
                clashing.add(name)
            found[name] = value
    return {name: value for name, value in found.items() if name not in clashing}


def scopes_of(tree: ast.Module) -> Iterator[ast.AST]:
    """Give the file and each function of it, the scopes in which a name stands for one value."""
    yield tree
    yield from (node for node in nodes_of(tree) if isinstance(node, FUNCTION_NODES))


def scope_nodes(scope: ast.AST) -> Iterator[ast.AST]:
    """Give the nodes of a scope, without those of the functions inside it."""
    waiting = list(ast.iter_child_nodes(scope))
    while waiting:
        node = waiting.pop(0)
        yield node
        if not isinstance(node, FUNCTION_NODES):
            waiting.extend(ast.iter_child_nodes(node))


def parameters_of(function: ast.AST) -> List[ast.arg]:
    """List the parameters of a function in their order, those that gather the rest included."""
    stated = function.args
    gathered = [argument for argument in (stated.vararg, stated.kwarg) if argument is not None]
    return [*stated.posonlyargs, *stated.args, *stated.kwonlyargs, *gathered]


def assigned_values(tree: ast.AST) -> Dict[str, ast.AST]:
    """Give the value of each name that a file assigns once, at any depth."""
    found: Dict[str, List[ast.AST]] = {}
    for node in nodes_of(tree):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
        for target in targets:
            if isinstance(target, ast.Name):
                found.setdefault(target.id, []).append(node.value)
    return {name: values[0] for name, values in found.items() if len(values) == 1}


def local_names(node: ast.AST) -> Set[str]:
    """Give the names that a function makes local: its arguments and each name it assigns."""
    names = {argument.arg for argument in ast.walk(node.args) if isinstance(argument, ast.arg)}
    names.update(item.id for item in nodes_of(node) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store))
    names.update(item.name for item in nodes_of(node) if isinstance(item, ast.ExceptHandler) and item.name)
    return names


def imported_names(tree: ast.Module) -> Dict[str, str]:
    """Give the full name behind each name that the imports of a Python file bind."""
    found: Dict[str, str] = {}
    for node in nodes_of(tree):
        if isinstance(node, ast.Import):
            found.update({alias.asname or alias.name.split(".")[0]: alias.name if alias.asname else alias.name.split(".")[0] for alias in node.names})
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.update({alias.asname or alias.name: f"{node.module}.{alias.name}" for alias in node.names})
    return found


def file_bindings(tree: ast.Module) -> Dict[str, str]:
    """Give, for each name that stands for a whole file, the file's name without its suffix: a module that is imported, or a file that is loaded by its path."""
    found: Dict[str, str] = {}
    for node in nodes_of(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            found.update({alias.asname or alias.name.split(".")[0]: alias.name.split(".")[-1] for alias in node.names})
    assigned = assigned_expressions(tree)
    for node in nodes_of(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            stems = [Path(piece.value).stem for piece in loaded_path_pieces(node.value, assigned) if isinstance(piece, ast.Constant) and isinstance(piece.value, str) and piece.value.endswith(PYTHON_SUFFIX)]
            found.update({target.id: stems[-1] for target in node.targets if stems and isinstance(target, ast.Name)})
    return found
