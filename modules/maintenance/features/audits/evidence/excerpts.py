"""Excerpts of code: of a function, the lines that a question is about, with the conditions around them and the lines that say what their names hold. Each excerpt keeps the whole text beside it, so that a verdict on it ends with any change of the code."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import FrozenSet, Iterable, Iterator, List, Optional, Sequence, Set

from .code_units import CodeFile, CodeUnit, first_line_of, is_docstring
from .pieces import Place

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True, eq=False)
class Step:
    """A statement inside a function: its own lines and expressions, without those of the statements inside it, and the lines that lead to it, such as the condition above it."""

    lines: FrozenSet[int]
    nodes: Sequence[ast.AST]
    leading: FrozenSet[int]


# CONSTANTS ---------------------------------------------------------------- #

# A function of at most so many characters is shown whole.
SHORT_FUNCTION_CHARS = 500

# HELPERS ---------------------------------------------------------------- #


def _blocks_of(node: ast.stmt) -> List[List[ast.stmt]]:
    """List the blocks of statements inside a statement, in the order of the code."""
    holders = [node, *getattr(node, "handlers", ()), *getattr(node, "cases", ())]
    return [*(holder.body for holder in holders if hasattr(holder, "body")), *(block for name in ("orelse", "finalbody") for block in [getattr(node, name, None)] if block)]


def _own_nodes(node: ast.stmt) -> List[ast.AST]:
    """List the nodes of a statement without the statements inside it."""
    found: List[ast.AST] = []
    waiting: List[ast.AST] = [node]
    while waiting:
        found.append(waiting.pop())
        waiting.extend(child for child in ast.iter_child_nodes(found[-1]) if not isinstance(child, ast.stmt) and not hasattr(child, "body") or isinstance(child, (ast.IfExp, ast.Lambda)))
    return found


def _steps_in(body: Iterable[ast.stmt], leading: FrozenSet[int] = frozenset()) -> Iterator[Step]:
    """Give each statement of a body and of the blocks inside it."""
    for node in body:
        blocks = _blocks_of(node)
        first = first_line_of(node)
        if not blocks:
            yield Step(frozenset(range(first, node.end_lineno + 1)), _own_nodes(node), leading)
            continue
        head = frozenset(range(first, max(first_line_of(blocks[0][0]), first + 1)))
        yield Step(head, _own_nodes(node), leading)
        after = blocks[0][0].lineno
        for block in blocks:
            yield from _steps_in(block, leading | head | frozenset(range(after, first_line_of(block[0]))))
            after = block[-1].end_lineno + 1


def _binding_lines(steps: Sequence[Step], lines: Set[int]) -> Set[int]:
    """Give the lines of the statements that say what the names of some lines hold, with what leads to them."""
    names = {node.id for step in steps if step.lines <= lines for node in step.nodes if isinstance(node, ast.Name)}
    return {line for step in steps if any(isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id in names for node in step.nodes) for line in step.lines | step.leading}


# CORE - EXCERPTS ---------------------------------------------------------------- #


def head_lines(node: ast.AST) -> Set[int]:
    """Give the lines of a function's decorators, signature, and docstring."""
    first = node.body[0]
    return set(range(first_line_of(node), first.end_lineno + 1 if is_docstring(first) else max(first_line_of(first), node.lineno + 1)))


def excerpt(unit: CodeUnit, hits: Iterable[ast.AST] = (), with_bindings: bool = True, whole_chars: int = SHORT_FUNCTION_CHARS) -> Place:
    """Give a unit as a place: whole when it is no function or has at most `whole_chars` characters, else its signature and its docstring with each statement that holds a hit, the conditions around it, and what the names in them are bound to."""
    whole = unit.place
    if not unit.is_function or len(whole.text) <= whole_chars:
        return whole
    wanted = {id(hit) for hit in hits}
    steps = list(_steps_in(unit.node.body))
    lines = {line for step in steps if any(id(node) in wanted for node in step.nodes) for line in step.lines | step.leading}
    if with_bindings:
        lines |= _binding_lines(steps, lines)
    return Place(whole.path, whole.first_line, whole.last_line, unit.file.unit_text(unit, lines | head_lines(unit.node)), whole.text)


def file_excerpt(file: CodeFile) -> Place:
    """Give a file as a place: the first paragraph of its description."""
    opening = file.docstring.partition("\n\n")[0]
    return Place(file.label, 1, len(file.lines), f"Description: {opening or 'none'}", "\n".join(file.lines))


def signature(unit: CodeUnit) -> Place:
    """Give a function as a place of one line: its name with its parameters, and its docstring."""
    whole = unit.place
    return Place(whole.path, whole.first_line, whole.last_line, f"{unit.name}({', '.join(unit.parameters)}): {ast.get_docstring(unit.node) or 'no docstring'}" if unit.is_function else whole.text, whole.text)


def outline(file: CodeFile, node: Optional[ast.ClassDef] = None) -> Place:
    """Give a file, or a class of it, as a place without the bodies of its functions, each of which is shown by its signature and its docstring."""
    first, last = (first_line_of(node), node.end_lineno) if node else (1, len(file.lines))
    lines = set(range(first, last + 1))
    functions = [unit for unit in file.functions if unit.first_line in lines]
    bodies = {line for unit in functions for line in range(unit.first_line, unit.last_line + 1)} - {line for unit in functions for line in head_lines(unit.node)}
    return Place(file.label, first, last, file.text_with_gaps(lines - bodies), file.text_of_lines(lines))
