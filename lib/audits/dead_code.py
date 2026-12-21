"""The audit `dead_code`: each function or method that no other line of the code names, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "dead_code"
WORD_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SHELL_FUNCTION_PATTERN = re.compile(r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(\)")

# A name that a runner or the language calls, so that no line of the code names it.
CALLED_BY_RUNNER_PATTERN = re.compile(r"^(test|setUp|tearDown|__)")

# HELPERS ---------------------------------------------------------------- #


def read_text(path: Path) -> str:
    """Read a file as text, giving an empty text when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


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
        for name, number in defined[path]:
            if CALLED_BY_RUNNER_PATTERN.match(name) or occurrences[name] > definition_counts[name]:
                continue
            findings.append(Finding(AUDIT_NAME, relative_name(folder, path), number, f"no other line names the function {name}"))
    return findings
