"""The audit `content_cuts`: each place in code that makes content smaller because of its size: that cuts it to a cap, or leaves it out where it is over one. A cap on content only warns."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Set, Tuple

from .findings import Finding, excerpt
from .files import read_lines, relative_name
from .python_code import BLOCK_FIELDS, PYTHON_SUFFIX, function_labels, last_name, nodes_of, parse_python
from .size_caps import LENGTH_CALL, SHOWN_NAME, Measure, is_cap, measure_of, plain_names, scopes_with_values

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "content_cuts"

CUTTING_CALLS = frozenset({"islice", "shorten"})
CUTTING_METHODS = frozenset({"read", "truncate"})
SHRINKING_METHODS = frozenset({"clear", "pop", "popitem", "popleft", "remove"})
REPORTING_CALLS = frozenset({"Finding", "critical", "debug", "error", "exception", "info", "warn", "warning"})

SHELL_SIZE = r"\"?(?:\$\{?\w*(?:cap|limit|max)\w*\}?|\d{3,})"
SHELL_CUT = re.compile(rf"\bhead\s+-c\s*{SHELL_SIZE}|\bcut\s+-[bc]\s*1?-{SHELL_SIZE}|\$\{{\w+:0:{SHELL_SIZE}", re.IGNORECASE)
COMMENT_START = "#"

CUT = "cuts content to a size"
LEFT_OUT = "leaves content out for its size"
MESSAGE = "{problem}, and a cap on content only warns, in the line \"{line}\""

# HELPERS ---------------------------------------------------------------- #


def message_nodes(tree: ast.AST) -> Set[int]:
    """Give the ids of the nodes that are part of a message: of an error, of what is added to the issues or reported, and of a text with words around it."""
    found: Set[int] = set()
    for node in nodes_of(tree):
        is_report = isinstance(node, ast.Call) and (last_name(node.func) in REPORTING_CALLS or "issue" in last_name(getattr(node.func, "value", None)))
        is_worded = isinstance(node, ast.JoinedStr) and any(isinstance(part, ast.Constant) and re.search(r"[A-Za-z]", str(part.value)) for part in node.values)
        if is_report or is_worded or isinstance(node, ast.Raise):
            found.update(map(id, ast.walk(node)))
    return found

# CORE - CUTS ---------------------------------------------------------------- #


def cut_bound(node: ast.AST) -> Tuple[Optional[ast.AST], Optional[ast.AST]]:
    """Give what a node cuts and the size it cuts it to, by a slice, a removal of the end, or a call, or two times None."""
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
        is_removal = isinstance(node.ctx, ast.Del)
        bound = node.slice.lower if is_removal else node.slice.upper
        is_from_start = is_removal or node.slice.lower is None or (isinstance(node.slice.lower, ast.Constant) and not node.slice.lower.value)
        return (node.value, bound) if is_from_start else (None, None)
    if isinstance(node, ast.Call) and last_name(node.func) in CUTTING_CALLS and node.args:
        return node.args[0], next((keyword.value for keyword in node.keywords if keyword.arg == "width"), node.args[-1] if len(node.args) > 1 else None)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in CUTTING_METHODS and len(node.args) == 1:
        return node.func.value, node.args[0]
    return None, None


def cut_lines(tree: ast.Module) -> Iterator[int]:
    """Give each line of a file that cuts something to a cap. A split keeps the rest by a slice that starts at the same place."""
    skipped = message_nodes(tree)
    rests = {(ast.dump(node.value), ast.dump(node.slice.lower)) for node in nodes_of(tree) if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and isinstance(node.slice, ast.Slice) and node.slice.lower is not None}
    for nodes, assigned in scopes_with_values(tree):
        for node in nodes:
            thing, bound = cut_bound(node) if id(node) not in skipped else (None, None)
            if thing is not None and is_cap(bound, assigned) and (ast.dump(thing), ast.dump(bound)) not in rests:
                yield node.lineno

# CORE - LEFT OUT ---------------------------------------------------------------- #


def uses(nodes: Sequence[ast.AST], names: Set[str]) -> bool:
    """Tell whether some statements use one of the names for more than a report of it or its size."""
    skipped = {number for node in nodes for number in message_nodes(node)}
    skipped.update(id(part) for node in nodes for call in ast.walk(node) if isinstance(call, ast.Call) and last_name(call.func) == LENGTH_CALL for part in ast.walk(call))
    return any(isinstance(part, ast.Name) and part.id in names and id(part) not in skipped for node in nodes for part in ast.walk(node))


def leaves_with_nothing(block: Sequence[ast.stmt]) -> bool:
    """Tell whether some statements end by leaving with no content: by the next turn of a loop, an error, or an empty value."""
    last = block[-1]
    if isinstance(last, ast.Return):
        value = last.value
        return value is None or (isinstance(value, ast.Constant) and not value.value) or (isinstance(value, (ast.Dict, ast.List, ast.Tuple)) and not list(ast.iter_child_nodes(value))[:-1])
    return isinstance(last, (ast.Break, ast.Continue, ast.Raise))


def leaves_out(node: ast.If, following: Sequence[ast.stmt], measure: Measure) -> bool:
    """Tell whether an `if` keeps what is within a cap and drops what is over it: by leaving before the content is used, by an empty value in its place, or by keeping it only within the cap."""
    names, is_over = measure
    over, within = (node.body, node.orelse) if is_over else (node.orelse, node.body)
    if is_over:
        emptied = any(isinstance(part, ast.Assign) and isinstance(part.value, ast.Constant) and set(map(last_name, part.targets)) & names for part in over)
        return emptied or (leaves_with_nothing(over) and uses([*within, *following], names))
    is_kept = uses(within, names)
    return is_kept and not over and (leaves_with_content(within) and not uses(following, names) and bool(following) or not isinstance(within[-1], (ast.Break, ast.Continue, ast.Raise, ast.Return)))


def leaves_with_content(block: Sequence[ast.stmt]) -> bool:
    """Tell whether some statements end by giving a value back."""
    return isinstance(block[-1], ast.Return) and block[-1].value is not None


def shrinks(node: ast.While, measure: Measure) -> bool:
    """Tell whether a loop takes parts of the content away as long as it is over a cap."""
    names, is_over = measure
    for part in ast.walk(node) if is_over else ():
        if isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute) and part.func.attr in SHRINKING_METHODS and last_name(part.func.value) in names:
            return True
        targets = part.targets if isinstance(part, (ast.Assign, ast.Delete)) else []
        if any(plain_names(target) & names for target in targets):
            return True
    return False


def left_out_lines(nodes: Sequence[ast.AST], assigned: Dict[str, ast.AST]) -> Iterator[int]:
    """Give each line among some nodes that leaves content out where it is over a cap."""
    for holder in nodes:
        for block in (value for value in (getattr(holder, field, None) for field in BLOCK_FIELDS) if isinstance(value, list)):
            for place, node in enumerate(block):
                measure = measure_of(node.test, assigned) if isinstance(node, (ast.If, ast.While)) else None
                if measure and (shrinks(node, measure) if isinstance(node, ast.While) else leaves_out(node, block[place + 1 :], measure)):
                    yield node.lineno
        if isinstance(holder, ast.IfExp):
            measure = measure_of(holder.test, assigned)
            over, within = (holder.body, holder.orelse) if measure and measure[1] else (holder.orelse, holder.body)
            if measure and plain_names(within) & measure[0] and isinstance(over, (ast.Constant, ast.Dict, ast.List)):
                yield holder.lineno
        elif isinstance(holder, ast.comprehension):
            for test in holder.ifs:
                measure = measure_of(test, assigned)
                if measure and not measure[1] and measure[0] & plain_names(holder.target):
                    yield test.lineno

# CORE - CONTENT CUTS ---------------------------------------------------------------- #


def python_problems(path: Path) -> List[Tuple[int, str]]:
    """List each line of a Python file that makes content smaller for its size, with what it does. A function named for what it shows shortens a text only to show it."""
    tree = parse_python(path)
    labels = function_labels(tree)
    shown = {node.lineno for node in nodes_of(tree) if hasattr(node, "lineno") and SHOWN_NAME.search(labels[id(node)].rpartition(" ")[2])}
    problems = {**{line: LEFT_OUT for nodes, assigned in scopes_with_values(tree) for line in left_out_lines(nodes, assigned)}, **dict.fromkeys(cut_lines(tree), CUT)}
    return sorted((line, problem) for line, problem in problems.items() if line not in shown)


def content_cut_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the code files that cuts content to a cap or leaves it out for its size, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in map(Path, files):
        lines = read_lines(path)
        if path.suffix == PYTHON_SUFFIX:
            problems = python_problems(path)
        else:
            problems = [(number, CUT) for number, line in enumerate(lines, start=1) if SHELL_CUT.search(line) and not line.lstrip().startswith(COMMENT_START)]
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, MESSAGE.format(problem=problem, line=excerpt(lines[line - 1].strip()))) for line, problem in problems)
    return findings
