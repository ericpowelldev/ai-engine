"""What code measures against a cap on content: the names of caps and of sizes, and what a condition compares."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from typing import Dict, Iterator, List, Optional, Set, Tuple

from .python_code import last_name, nodes_of
from .python_scopes import assigned_values, scope_nodes, scopes_of

# TYPES ---------------------------------------------------------------- #

# The names of what a condition measures, and whether it holds where the size is over the cap.
Measure = Tuple[Set[str], bool]

# CONSTANTS ---------------------------------------------------------------- #

# The name of a cap, and the smallest typed number that is a size of content and not a count of digits, parts, or levels.
CAP_NAME = re.compile(r"(?:^|_)(?:budget|caps?|ceiling|limits?|max|maximum)(?:_|$)", re.IGNORECASE)
SMALLEST_SIZE = 100

# The names of a size of content, and of a function that tells whether one is over a cap.
SIZE_NAME = re.compile(r"(?:^|_)(?:bytes|chars|characters|length|lines|size|tokens|words)(?:_|$)", re.IGNORECASE)
OVER_NAME = re.compile(r"(?:^|_)(?:exceeds|over|oversized|too_(?:big|large|long|many))(?:_|$)", re.IGNORECASE)

# The words in the name of a cap or of a function that shorten a text to show it, or hold a number of things that are no content.
SHOWN_NAME = re.compile(r"(?:^|_)(?:attempts?|batch|cache|chunks?|columns?|depth|digits|excerpt|excerpts|issues?|listed|message|messages|preview|retries|shown|warnings?|width)(?:_|$)", re.IGNORECASE)
LENGTH_CALL = "len"
OVER_ORDER = (ast.Gt, ast.GtE)
WITHIN_ORDER = (ast.Lt, ast.LtE)

# HELPERS ---------------------------------------------------------------- #


def values_by_name(tree: ast.AST) -> Dict[str, ast.AST]:
    """Give the value of each name that a file or a function assigns once, and for one that adds sizes up, the size that it adds."""
    added = {node.target.id: node.value for node in nodes_of(tree) if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add) and isinstance(node.target, ast.Name) and measured_names(node.value, {})}
    return {**assigned_values(tree), **added}


def scopes_with_values(tree: ast.Module) -> Iterator[Tuple[List[ast.AST], Dict[str, ast.AST]]]:
    """Give the nodes of each function of a file, and of its top level, with the values of the names there, for which those of the whole file stand in."""
    of_the_file = values_by_name(tree)
    for scope in scopes_of(tree):
        yield [scope, *scope_nodes(scope)], {**of_the_file, **values_by_name(scope)}


def is_cap(node: Optional[ast.AST], assigned: Dict[str, ast.AST], with_assigned: bool = True) -> bool:
    """Tell whether an expression is worked out from a cap on content: a name or a key for one, itself or by the name that holds it, or a typed number that is a size."""
    if node is None:
        return False
    called = {id(call.func) for call in ast.walk(node) if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in ("max", "min")}
    texts = [part.value if isinstance(part, ast.Constant) and isinstance(part.value, str) else last_name(part) for part in ast.walk(node) if id(part) not in called]
    if any(map(SHOWN_NAME.search, texts)):
        return False
    is_number = isinstance(node, ast.Constant) and isinstance(node.value, int) and node.value >= SMALLEST_SIZE
    stands_for = assigned.get(node.id) if with_assigned and isinstance(node, ast.Name) else None
    return is_number or any(map(CAP_NAME.search, texts)) or is_cap(stands_for, assigned, with_assigned=False)


def measured_names(node: ast.AST, assigned: Dict[str, ast.AST]) -> Set[str]:
    """Give the names of the content whose size an expression is, or none for any other expression."""
    if isinstance(node, ast.Name) and node.id in assigned:
        found = measured_names(assigned[node.id], {})
        if found:
            return found | {node.id}
    sizes = [part for part in ast.walk(node) if isinstance(part, ast.Call) and last_name(part.func) == LENGTH_CALL]
    if sizes:
        return {name for size in sizes for argument in size.args for name in plain_names(argument)}
    return plain_names(node) if SIZE_NAME.search(last_name(node)) else set()


def plain_names(node: ast.AST) -> Set[str]:
    """Give the names that an expression uses, without its attributes and without what it calls by a plain name."""
    called = {id(call.func) for call in ast.walk(node) if isinstance(call, ast.Call)}
    return {part.id for part in ast.walk(node) if isinstance(part, ast.Name) and id(part) not in called}


def measure_of(test: ast.AST, assigned: Dict[str, ast.AST]) -> Optional[Measure]:
    """Give what a condition measures against a cap, and whether it holds for what is over it, or None for any other condition."""
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        inner = measure_of(test.operand, assigned)
        return (inner[0], not inner[1]) if inner else None
    if isinstance(test, ast.BoolOp):
        return next(filter(None, (measure_of(part, assigned) for part in test.values)), None)
    if isinstance(test, ast.Call) and OVER_NAME.search(last_name(test.func)):
        return {name for argument in test.args for name in plain_names(argument)}, True
    if not isinstance(test, ast.Compare) or len(test.ops) != 1 or not isinstance(test.ops[0], (*OVER_ORDER, *WITHIN_ORDER)):
        return None
    left, right, is_over = test.left, test.comparators[0], isinstance(test.ops[0], OVER_ORDER)
    for size, cap, holds_over in ((left, right, is_over), (right, left, not is_over)):
        names = measured_names(size, assigned) if is_cap(cap, assigned) else set()
        if names:
            return names, holds_over
    return None
