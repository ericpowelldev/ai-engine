"""The audit `system_checks`: each place where a module's code asks which operating system it runs on, by an attribute of `os`, `platform`, or `sys` that names it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, Sequence, Set

from .findings import Finding
from .files import relative_name
from .python_code import PYTHON_SUFFIX, nodes_of, parse_text

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "system_checks"

# The attributes of each module that name the operating system.
SYSTEM_ATTRIBUTES = {"os": ("name", "uname"), "platform": ("system",), "sys": ("getwindowsversion", "platform")}

# HELPERS ---------------------------------------------------------------- #


def system_modules(tree: ast.AST) -> Dict[str, str]:
    """Map each name that a file binds to a module of `SYSTEM_ATTRIBUTES` to that module's own name."""
    bound = {name: name for name in SYSTEM_ATTRIBUTES}
    bound.update({alias.asname: alias.name for node in nodes_of(tree) if isinstance(node, ast.Import) for alias in node.names if alias.asname and alias.name in SYSTEM_ATTRIBUTES})
    return bound


def system_asked(node: ast.AST, modules: Dict[str, str]) -> List[str]:
    """Give what names the operating system, such as `os.name`, when a node reads it as an attribute or in an import, else nothing."""
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.attr in SYSTEM_ATTRIBUTES.get(modules.get(node.value.id, ""), ()):
        return [f"{modules[node.value.id]}.{node.attr}"]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module in SYSTEM_ATTRIBUTES:
        return [f"{node.module}.{alias.name}" for alias in node.names if alias.name in SYSTEM_ATTRIBUTES[node.module]]
    return []


def file_checks(path: Path, folder: Path) -> List[Finding]:
    """List the findings of one Python file in line order, or none when it cannot be parsed."""
    try:
        tree = parse_text(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return []
    modules = system_modules(tree)
    found: Set[tuple] = {(node.lineno, asked) for node in nodes_of(tree) for asked in system_asked(node, modules)}
    return [Finding(AUDIT_NAME, relative_name(folder, path), line, f"asks {asked}: call a helper of the library that works on every system") for line, asked in sorted(found)]


# CORE - SYSTEM CHECKS ---------------------------------------------------------------- #


def system_check_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each place in the Python files given that asks which operating system it runs on."""
    return [finding for path in files if path.suffix == PYTHON_SUFFIX for finding in file_checks(path, folder)]
