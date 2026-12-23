"""The audit `code_form`: each Python or shell file opens with a description and has section separators in the standard form, labels, and order, and each Python function has a docstring of one physical line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Container, List, Sequence, Set, Tuple

from .findings import Finding
from .files import read_lines, relative_name
from .python_code import PYTHON_SUFFIX, UNTITLED_METHOD_PATTERN, nodes_of, parse_text

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "code_form"
SECTION_ORDER = ("IMPORTS", "TYPES", "ARGUMENTS", "CONSTANTS", "VARIABLES", "HELPERS", "CORE", "EXPORTS", "EXECUTE")
SEPARATOR_DASHES = 64
# A word of a section label, which a hyphen may join, such as `ON-DEMAND`.
WORD = r"[A-Z]+(?:-[A-Z]+)*"
LABEL = rf"{WORD}(?: {WORD})*(?: - {WORD}(?: {WORD})*)?"
SEPARATOR_PATTERN = re.compile(rf"^# ({LABEL}) -{{{SEPARATOR_DASHES}}} #$")
LOOSE_SEPARATOR_PATTERN = re.compile(r"^#\s*[A-Z][A-Z -]*?\s*-{3,}\s*#?\s*$")

# HELPERS ---------------------------------------------------------------- #


def quoted_lines(tree: ast.AST) -> Set[int]:
    """Give the numbers of the lines that a Python string of several lines holds after its first line."""
    return {
        number
        for node in nodes_of(tree)
        if isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str))
        for number in range(node.lineno + 1, node.end_lineno + 1)
    }


def check_separators(lines: List[str], quoted: Container[int] = ()) -> List[Tuple[int, str]]:
    """Check the section separators of a file, the quoted lines left out: at least one, each in the standard form, with labels from the list and in its order, and a name on `CORE`."""
    problems: List[Tuple[int, str]] = []
    seen = False
    last_rank = -1
    for number, line in enumerate(lines, start=1):
        if number in quoted:
            continue
        strict = SEPARATOR_PATTERN.match(line)
        if not strict:
            if LOOSE_SEPARATOR_PATTERN.match(line):
                problems.append((number, "a section separator is not in the standard form"))
            continue
        seen = True
        base, _dash, name = strict.group(1).partition(" - ")
        if base == "CORE" and not name:
            problems.append((number, "the section CORE has no name"))
        if base not in SECTION_ORDER:
            problems.append((number, "a section label is not one of the standard labels"))
        elif SECTION_ORDER.index(base) < last_rank:
            problems.append((number, f"the section {base} is out of order"))
        else:
            last_rank = SECTION_ORDER.index(base)
    if not seen:
        problems.append((1, "the file has no section separator"))
    return problems


def python_function_problems(tree: ast.AST) -> List[Tuple[int, str]]:
    """Check the docstring of each function and method: present, and one physical line. Test methods and special methods need none."""
    problems: List[Tuple[int, str]] = []
    for node in nodes_of(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = node.body[0] if node.body else None
        has_docstring = isinstance(body, ast.Expr) and isinstance(body.value, ast.Constant) and isinstance(body.value.value, str)
        if not has_docstring:
            if not UNTITLED_METHOD_PATTERN.match(node.name):
                problems.append((node.lineno, f"the function {node.name} has no docstring"))
        elif body.end_lineno != body.lineno:
            problems.append((node.lineno, f"the docstring of {node.name} spans more than one line"))
    return problems


def check_python(text: str, lines: List[str]) -> List[Tuple[int, str]]:
    """Check a Python file: its opening description, its separators, and its docstrings."""
    try:
        tree = parse_text(text)
    except (SyntaxError, ValueError) as error:
        return [(1, f"the file cannot be parsed: {error}")]
    problems = [] if ast.get_docstring(tree) else [(1, "the file does not open with a description")]
    return problems + check_separators(lines, quoted_lines(tree)) + python_function_problems(tree)


def check_shell(lines: List[str]) -> List[Tuple[int, str]]:
    """Check a shell file: a comment block of description after the first line, and its separators."""
    body = [line for line in lines[1:] if line.strip()] if lines and lines[0].startswith("#!") else [line for line in lines if line.strip()]
    first = body[0] if body else ""
    described = first.startswith("#") and not LOOSE_SEPARATOR_PATTERN.match(first)
    problems = [] if described else [(1, "the file does not open with a description")]
    return problems + check_separators(lines)


def check_file(path: Path) -> List[Tuple[int, str]]:
    """Check one code file by its kind."""
    lines = read_lines(path)
    if path.suffix == PYTHON_SUFFIX:
        return check_python("\n".join(lines) + "\n", lines)
    return check_shell(lines)

# CORE - CODE FORM ---------------------------------------------------------------- #


def code_form_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each way in which a Python or shell file differs from the standard of form, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in files:
        name = relative_name(folder, path)
        findings.extend(Finding(AUDIT_NAME, name, number, message) for number, message in check_file(path))
    return findings
