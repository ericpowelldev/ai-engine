"""The audit `dead_code`: each function or method that no other line of the code names, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import importlib
import importlib.util
import os
import re
import sys
import sysconfig
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "dead_code"
WORD_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SHELL_FUNCTION_PATTERN = re.compile(r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(\)")

# A name that a runner or the language calls, so that no line of the code names it.
CALLED_BY_RUNNER_PATTERN = re.compile(r"^(test|setUp|tearDown|__)")

# The origins of a module that is part of Python itself and has no file.
FILELESS_ORIGINS = ("built-in", "frozen")
INSTALLED_PACKAGES_FOLDER = "site-packages"

# HELPERS ---------------------------------------------------------------- #


def read_text(path: Path) -> str:
    """Read a file as text, giving an empty text when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def imported_names(tree: ast.Module) -> Dict[str, str]:
    """Give the full name behind each name that the imports of a Python file bind."""
    found: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update({alias.asname or alias.name.split(".")[0]: alias.name if alias.asname else alias.name.split(".")[0] for alias in node.names})
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.update({alias.asname or alias.name: f"{node.module}.{alias.name}" for alias in node.names})
    return found


def is_library_module(name: str) -> bool:
    """Tell whether a top-level module is of the standard library: by Python's own list, or by where the module lives on a version of Python without the list."""
    listed = getattr(sys, "stdlib_module_names", None)
    if listed is not None:
        return name in listed
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return False
    origin = spec.origin if spec is not None else None
    if name in sys.builtin_module_names or origin in FILELESS_ORIGINS:
        return True
    library = os.path.realpath(sysconfig.get_paths()["stdlib"]) + os.sep
    place = os.path.realpath(origin) if origin else ""
    return place.startswith(library) and INSTALLED_PACKAGES_FOLDER not in Path(place[len(library):]).parts


def library_class(base: ast.expr, imports: Dict[str, str]) -> Optional[type]:
    """Give the class of the standard library that a class names as its base, or None for any other base."""
    parts: List[str] = []
    while isinstance(base, ast.Attribute):
        parts.insert(0, base.attr)
        base = base.value
    if not isinstance(base, ast.Name) or base.id not in imports:
        return None
    parts = imports[base.id].split(".") + parts
    if not is_library_module(parts[0]):
        return None
    try:
        found = getattr(importlib.import_module(".".join(parts[:-1])), parts[-1])
    except (ImportError, AttributeError, ValueError):
        return None
    return found if isinstance(found, type) else None


def library_method_lines(text: str) -> Set[int]:
    """Give the lines of the methods that the standard library calls: each that overrides a member of a base class, and each `visit_` method of a syntax tree visitor."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    imports = imported_names(tree)
    found: Set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [base for base in (library_class(base, imports) for base in node.bases) if base]
        visits = any(issubclass(base, ast.NodeVisitor) for base in bases)
        found.update(
            method.lineno
            for method in node.body
            if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and (any(hasattr(base, method.name) for base in bases) or (visits and method.name.startswith("visit_")))
        )
    return found


def python_definitions(text: str) -> List[Tuple[str, int]]:
    """List the name and line of each function and method that a Python text defines."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    return [(node.name, node.lineno) for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def shell_definitions(text: str) -> List[Tuple[str, int]]:
    """List the name and line of each function that a shell text defines."""
    found = ((SHELL_FUNCTION_PATTERN.match(line), number) for number, line in enumerate(text.splitlines(), start=1))
    return [(match.group(1), number) for match, number in found if match]


def definitions_of(path: Path, text: str) -> List[Tuple[str, int]]:
    """List the definitions of a code file by its kind."""
    return python_definitions(text) if path.suffix == ".py" else shell_definitions(text)


# CORE - DEAD CODE ---------------------------------------------------------------- #


def dead_code_findings(files: Sequence[Path], uses: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each definition in the files whose name occurs nowhere but in definitions of that name, across the files and the uses (more code files whose names count as a use), with each path relative to the folder."""
    texts = {path: read_text(path) for path in dict.fromkeys([*files, *uses])}
    defined: Dict[Path, List[Tuple[str, int]]] = {path: definitions_of(path, text) for path, text in texts.items()}
    occurrences = Counter(word for text in texts.values() for word in WORD_PATTERN.findall(text))
    definition_counts = Counter(name for found in defined.values() for name, _ in found)
    findings: List[Finding] = []
    for path in files:
        called = library_method_lines(texts[path]) if path.suffix == ".py" else set()
        for name, number in defined[path]:
            if number in called or CALLED_BY_RUNNER_PATTERN.match(name) or occurrences[name] > definition_counts[name]:
                continue
            findings.append(Finding(AUDIT_NAME, relative_name(folder, path), number, f"no other line names the function {name}"))
    return findings
