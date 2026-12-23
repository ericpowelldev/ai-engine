"""The audit `loads_by_path`: each use of `sys.path` or `sys.modules` in a module's code, and each import of a file of the module by the file's bare name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Container, List, Sequence, Set

from .findings import Finding
from .files import list_text_files, relative_name
from .python_code import PYTHON_SUFFIX, is_library_module, nodes_of, parse_text

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "loads_by_path"
SYS_MODULE_NAME = "sys"

# The attributes of `sys` through which a file finds or drops another file by a bare name.
IMPORT_STATE_ATTRIBUTES = ("modules", "path")

# HELPERS ---------------------------------------------------------------- #


def names_of_sys(tree: ast.AST) -> Set[str]:
    """Give the names that the imports of a file bind to `sys`, and `sys` itself."""
    renamed = {alias.asname for node in nodes_of(tree) if isinstance(node, ast.Import) for alias in node.names if alias.name == SYS_MODULE_NAME and alias.asname}
    return renamed | {SYS_MODULE_NAME}


def import_state_used(node: ast.AST, sys_names: Container[str]) -> List[str]:
    """Give `sys.path` or `sys.modules` when a node uses it, as an attribute of `sys` or in an import from `sys`, else nothing."""
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in sys_names and node.attr in IMPORT_STATE_ATTRIBUTES:
        return [f"{SYS_MODULE_NAME}.{node.attr}"]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module == SYS_MODULE_NAME:
        return [f"{SYS_MODULE_NAME}.{alias.name}" for alias in node.names if alias.name in IMPORT_STATE_ATTRIBUTES]
    return []


def bare_names_imported(node: ast.AST) -> List[str]:
    """Give the first part of each name that an absolute import names, or nothing for any other node."""
    if isinstance(node, ast.Import):
        return [alias.name.split(".")[0] for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return [node.module.split(".")[0]]
    return []


def file_problems(path: Path, sibling_names: Container[str], folder: Path, with_import_state: bool) -> List[Finding]:
    """List the findings of one Python file in line order, or none when it cannot be parsed."""
    try:
        tree = parse_text(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return []
    where, sys_names = relative_name(folder, path), names_of_sys(tree)
    found: Set[tuple] = set()
    for node in nodes_of(tree):
        used_state = import_state_used(node, sys_names) if with_import_state else []
        found.update((node.lineno, f"uses {used}: load a file by a relative import or by its path") for used in used_state)
        found.update((node.lineno, f"imports {name}, a file of its own module, by its bare name") for name in bare_names_imported(node) if name in sibling_names)
    return [Finding(AUDIT_NAME, where, line, message) for line, message in sorted(found)]


# CORE - LOADS BY PATH ---------------------------------------------------------------- #


def loads_by_path_findings(files: Sequence[Path], folder: Path, with_import_state: bool = True) -> List[Finding]:
    """Report each use of `sys.path` or `sys.modules` in the Python files given, and each bare import of a file of the module in `folder`, fixtures left out. Without `with_import_state`, for the code that does the loading, only bare imports are reported. A file that has the name of a standard library module shadows no import of it."""
    stems = {path.stem for path in list_text_files(folder, (PYTHON_SUFFIX,))}
    sibling_names = {stem for stem in stems if not is_library_module(stem)}
    return [finding for path in files if path.suffix == PYTHON_SUFFIX for finding in file_problems(path, sibling_names, folder, with_import_state)]
