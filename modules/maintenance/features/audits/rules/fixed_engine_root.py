"""The audit `fixed_engine_root`: each script that works on the engine's own files at a place that it works out itself, and that takes no argument by which the engine's folder can be given."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Set, Tuple

from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

from .findings import Finding
from .files import relative_name
from .python_code import FUNCTION_NODES, last_name, nodes_of, parse_python
from .python_scopes import parameters_of
from .written_places import SAME_PLACE, is_root

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "fixed_engine_root"

# An argument of a script, or a parameter of its main function, by which its caller gives the place that it works on.
PLACE_ARGUMENT = re.compile(r"(?:^|[-_])(?:atlas|dir|directory|engine|file|files|folder|module|path|paths|profile|project|repo|repository|root|target)(?:[-_]|$)")
ENGINE_PARAMETER = re.compile(r"(?:^|_)(?:engine|root)(?:_|$)")
ARGUMENT_CALL = "add_argument"
MAIN_NAME = "__main__"

# What asks nothing of the engine's files: the places where Python looks for code, the entry script, and a question about another path.
OTHER_USES = frozenset({"entry_script_path", "is_inside", "is_relative_to", "relative_to", "relpath", "same_folder"})
IMPORT_PATH = ("sys", "path")
ENTRY_SCRIPT_NAME = re.compile(rf"^{re.escape(ENTRY_SCRIPT_FILE_NAME)}$|^ENTRY_SCRIPT")

MESSAGE = "the script works on the files of the engine at a place that it works out itself, and takes no argument for the engine's folder"

# HELPERS ---------------------------------------------------------------- #


def main_calls(tree: ast.Module) -> Optional[Set[str]]:
    """Give the names of what a file calls when it runs as a script, or None for a file that is no script."""
    guards = [node for node in tree.body if isinstance(node, ast.If) and any(isinstance(part, ast.Constant) and part.value == MAIN_NAME for part in ast.walk(node.test))]
    return {last_name(call.func) for guard in guards for call in ast.walk(guard) if isinstance(call, ast.Call)} if guards else None


def takes_the_place(tree: ast.Module, called: Set[str]) -> bool:
    """Tell whether a script can be given the place that it works on: by an argument for one, or by a parameter of its main function for the engine's folder."""
    for node in nodes_of(tree):
        if isinstance(node, ast.Call) and last_name(node.func) == ARGUMENT_CALL and any(isinstance(name, ast.Constant) and PLACE_ARGUMENT.search(str(name.value).lstrip("-")) for name in node.args):
            return True
        if isinstance(node, FUNCTION_NODES) and node.name in called and any(ENGINE_PARAMETER.search(argument.arg) for argument in parameters_of(node)):
            return True
    return False

# CORE - USES ---------------------------------------------------------------- #


def uses_of_the_root(tree: ast.Module, path: Path, engine_root: Path) -> Iterator[int]:
    """Give each line that uses the engine's folder, itself or by a name that holds it, for anything but the import of code, the entry script, or a question about another path."""
    held = {last_name(target) for node in nodes_of(tree) if isinstance(node, ast.Assign) and is_wrapped_root(node.value, path, engine_root) for target in node.targets if isinstance(target, ast.Name)}
    waiting: List[Tuple[ast.AST, bool]] = [(tree, False)]
    while waiting:
        node, is_left_out = waiting.pop()
        if isinstance(node, ast.Assign) and is_wrapped_root(node.value, path, engine_root):
            continue
        is_left_out = is_left_out or asks_no_file(node)
        if is_root(node, path, engine_root) or (isinstance(node, ast.Name) and node.id in held and isinstance(node.ctx, ast.Load)):
            if not is_left_out:
                yield node.lineno
            continue
        waiting.extend((child, is_left_out) for child in ast.iter_child_nodes(node))


def is_wrapped_root(node: ast.AST, path: Path, engine_root: Path) -> bool:
    """Tell whether an expression is the engine's folder, as a path or a text of it."""
    if is_root(node, path, engine_root):
        return True
    inner = node.args[0] if isinstance(node, ast.Call) and node.args else node.func.value if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) else None
    return inner is not None and last_name(node.func) in SAME_PLACE and is_wrapped_root(inner, path, engine_root)


def asks_no_file(node: ast.AST) -> bool:
    """Tell whether an expression uses a folder for something else than its files."""
    if isinstance(node, ast.Compare):
        return True
    if isinstance(node, ast.Call):
        owner = node.func.value if isinstance(node.func, ast.Attribute) else None
        is_import_path = isinstance(owner, ast.Attribute) and (last_name(owner.value), owner.attr) == IMPORT_PATH
        if is_import_path or last_name(node.func) in OTHER_USES:
            return True
    pieces = [node.right] if isinstance(node, ast.BinOp) else node.args if isinstance(node, ast.Call) else []
    return any(ENTRY_SCRIPT_NAME.search(str(piece.value) if isinstance(piece, ast.Constant) else last_name(piece)) for piece in pieces)

# CORE - FIXED ENGINE ROOT ---------------------------------------------------------------- #


def fixed_engine_root_findings(files: Sequence[Path], folder: Path, engine_root: Path) -> List[Finding]:
    """Report each script among the Python files, the entry script left out, that uses the engine's folder and cannot be given another one, at the first line that does, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in (path for path in map(Path, files) if path.resolve() != Path(engine_root).resolve() / ENTRY_SCRIPT_FILE_NAME):
        tree = parse_python(path)
        called = main_calls(tree)
        if called is None or takes_the_place(tree, called):
            continue
        lines = sorted(uses_of_the_root(tree, path.resolve(), Path(engine_root).resolve()))
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, MESSAGE) for line in lines[:1])
    return findings
