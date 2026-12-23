"""The audit `swallowed_errors`: each place where code catches every error, does nothing with it, and gives no reason in a comment. A comment that only quiets a checker of code gives none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Optional, Sequence

from .findings import Finding
from .files import read_lines, relative_name
from .python_code import function_labels, last_name, nodes_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "swallowed_errors"
BROAD_ERRORS = ("BaseException", "Exception")
SUPPRESSING_CALL = "suppress"
SWALLOWS_MESSAGE = "catches every error, does nothing with it, and gives no reason in a comment"

# The calls that give an empty value when they take nothing.
EMPTY_VALUE_CALLS = ("bytes", "dict", "frozenset", "list", "set", "str", "tuple")

COMMENT_PATTERN = re.compile(r"(?:^|\s)#(.*)$")
# What a comment says to a checker of code, with the codes that it names.
CHECKER_WORDS = re.compile(r"\b(?:noqa|nosec|pragma|pylint|type|pyright|mypy)\b(?:\s*:\s*[\w-]+(?:\[[\w, -]*\]|=[\w,-]+)?(?:\s*,\s*[\w-]+)*)?(?:\s+cover\b)?", re.IGNORECASE)
WORD_PATTERN = re.compile(r"[^\W\d_]{2,}")
# A reason is a statement, so it takes more than a word or two.
MIN_REASON_WORDS = 3

# HELPERS ---------------------------------------------------------------- #


def catches_everything(caught: Optional[ast.AST]) -> bool:
    """Tell whether a handler catches every error: it names none, or a broad one, alone or among others."""
    if caught is None:
        return True
    return any(last_name(name) in BROAD_ERRORS for name in (caught.elts if isinstance(caught, ast.Tuple) else [caught]))


def is_empty_value(node: Optional[ast.AST]) -> bool:
    """Tell whether an expression is an empty value, or several of them."""
    if node is None:
        return True
    if isinstance(node, ast.Constant):
        return not node.value
    if isinstance(node, (ast.List, ast.Set, ast.Tuple)):
        return all(map(is_empty_value, node.elts))
    if isinstance(node, ast.Dict):
        return not node.keys
    return isinstance(node, ast.Call) and last_name(node.func) in EMPTY_VALUE_CALLS and not node.args and not node.keywords


def does_nothing(statement: ast.stmt) -> bool:
    """Tell whether a statement of a handler does nothing with the error: it passes, goes on, or gives an empty value."""
    if isinstance(statement, (ast.Break, ast.Continue, ast.Pass)):
        return True
    if isinstance(statement, ast.Expr):
        return isinstance(statement.value, ast.Constant)
    return isinstance(statement, (ast.Assign, ast.Return)) and is_empty_value(statement.value)


def gives_reason(comment: str) -> bool:
    """Tell whether a comment says something besides what it says to a checker of code."""
    return len(WORD_PATTERN.findall(CHECKER_WORDS.sub(" ", comment))) >= MIN_REASON_WORDS


def reason_lines(lines: Sequence[str], first: int, last: int) -> List[str]:
    """Give the lines of a statement, counted from 1, with the comment lines directly above and below it."""
    start, end = first - 1, last
    while start and lines[start - 1].lstrip().startswith("#"):
        start -= 1
    while end < len(lines) and lines[end].lstrip().startswith("#"):
        end += 1
    return list(lines[start:end])


def has_reason(lines: Sequence[str], first: int, last: int) -> bool:
    """Tell whether the comments of a statement, together, give a reason."""
    comments = (COMMENT_PATTERN.search(line) for line in reason_lines(lines, first, last))
    return gives_reason(" ".join(comment.group(1) for comment in comments if comment))


# CORE - SWALLOWED ERRORS ---------------------------------------------------------------- #


def swallowing_line(node: ast.AST, lines: Sequence[str]) -> int:
    """Give the line where a node swallows every error without a reason, a handler or a `with suppress(...)`, or 0."""
    if isinstance(node, ast.ExceptHandler):
        swallows = catches_everything(node.type) and all(map(does_nothing, node.body))
        return node.lineno if swallows and not has_reason(lines, node.lineno, node.end_lineno) else 0
    if isinstance(node, (ast.With, ast.AsyncWith)):
        calls = [item.context_expr for item in node.items if isinstance(item.context_expr, ast.Call)]
        swallows = any(last_name(call.func) == SUPPRESSING_CALL and any(map(catches_everything, call.args)) for call in calls)
        return node.lineno if swallows and not has_reason(lines, node.lineno, node.body[0].lineno - 1) else 0
    return 0


def swallowed_error_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each place of the Python files that catches every error, does nothing with it, and gives no reason, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in files:
        lines = read_lines(path)
        tree = parse_python(path)
        labels = function_labels(tree)
        found = sorted((line, labels[id(node)]) for node in nodes_of(tree) for line in [swallowing_line(node, lines)] if line)
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, f"{label} {SWALLOWS_MESSAGE}") for line, label in found)
    return findings
