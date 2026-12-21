"""The audit `file_name_literals`: each string literal in code that equals a file or folder name that the engine's names file states."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import List, Sequence, Set

from lib.audits.findings import Finding
from lib.audits.inventory import relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "file_name_literals"
NAMES_FILE_LABEL = "baseline/file_names.py"

# HELPERS ---------------------------------------------------------------- #


def parse_python(path: Path) -> ast.AST:
    """Parse a Python file, giving an empty module when it cannot be read or parsed."""
    try:
        return ast.parse(Path(path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return ast.Module(body=[], type_ignores=[])


def docstring_nodes(tree: ast.AST) -> Set[int]:
    """Give the ids of the string nodes that are docstrings, which are text and not values."""
    holders = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    found: Set[int] = set()
    for node in ast.walk(tree):
        first = node.body[0] if isinstance(node, holders) and node.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            found.add(id(first.value))
    return found


def file_name_values(names_file: Path) -> Set[str]:
    """Read the text values that a file assigns to constants at its top level, which for the engine's names file are its file and folder names."""
    return {
        node.value.value
        for node in parse_python(names_file).body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and node.value.value
    }


# CORE - FILE NAME LITERALS ---------------------------------------------------------------- #


def file_name_literal_findings(files: Sequence[Path], folder: Path, names_file: Path) -> List[Finding]:
    """Report each string literal of the Python files, docstrings left out, that equals a value of the names file (never reported inside the names file itself), with each path relative to the folder."""
    names = file_name_values(names_file)
    findings: List[Finding] = []
    for path in files:
        if not names or Path(path).resolve() == Path(names_file).resolve():
            continue
        tree = parse_python(path)
        skipped = docstring_nodes(tree)
        literals = [node for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped and node.value in names]
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), node.lineno, f"the text {node.value!r} is typed in place of its name in {NAMES_FILE_LABEL}") for node in sorted(literals, key=lambda node: (node.lineno, node.col_offset)))
    return findings
