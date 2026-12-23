"""The functions that read a field of an agent's event or of an agent's file by a key that they type, found by the name of what they read and through the calls that pass it on."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from typing import FrozenSet, List, Optional

from .code_units import CodeIndex, CodeUnit, FoundNodes
from .path_searches import Origins, PathSearch, argument_parameters, bound_origins, origins_of
from ..rules.python_code import last_name

# CONSTANTS ---------------------------------------------------------------- #

# What an agent sends or writes, by the names that hold it.
AGENT_DATA_NAME = re.compile(r"(?:^|_)(?:events?|hook_input|payload|stdin|transcript)(?:_|$)", re.IGNORECASE)
# The function of a watcher, whose first parameter is an agent's event, and the parameter that tells it apart.
WATCH_NAME = "watch"
WATCH_PARAMETER = "wired_folder"
AGENT_DATA = frozenset({"agent"})
# A key of a field, not a sentence.
KEY_TEXT = re.compile(r"^[A-Za-z][\w.-]*$")
LOOKUP_METHOD = "get"
TYPE_QUESTIONS = frozenset({"getattr", "hasattr", "isinstance"})

# CORE - SEARCH ---------------------------------------------------------------- #


class EventSearch(PathSearch):
    """The search for the reads of an agent's data: what a name or a parameter holds of it, and each key that is typed where it is read."""

    def __init__(self, index: CodeIndex) -> None:
        super().__init__(index)
        self.taken = {unit: set(unit.parameters[:1]) if unit.short_name == WATCH_NAME and WATCH_PARAMETER in unit.parameters else set() for unit in self.units}

    def _reader(self, node: ast.AST, bound: Origins) -> Optional[FrozenSet[str]]:
        """Mark a name or a field that is named for what an agent sends, and go on to the object of a field or a lookup."""
        if isinstance(node, (ast.Attribute, ast.Name)):
            name = last_name(node)
            if not name.isupper() and AGENT_DATA_NAME.search(name):
                return AGENT_DATA
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == LOOKUP_METHOD:
            return origins_of(node.func.value, bound, self._reader)
        return None

    def _bound_in(self, unit: CodeUnit) -> Origins:
        """Give what each name of a unit holds."""
        return bound_origins({name: AGENT_DATA for name in self.taken[unit]}, self.bindings[unit], self._reader)

    def _spread(self, unit: CodeUnit) -> bool:
        """Mark each parameter that a unit gives an agent's data to, and tell whether any is new."""
        bound = self._bound_in(unit)
        before = sum(map(len, self.taken.values()))
        for call in self.calls[unit]:
            for other in self.index.reached_by(unit, call.func):
                if other in self.taken:
                    self.taken[other].update(name for name, argument in argument_parameters(other, call) if isinstance(argument, (ast.Name, ast.Attribute, ast.Subscript)) and origins_of(argument, bound, self._reader))
        return before != sum(map(len, self.taken.values()))

    def _is_key(self, unit: CodeUnit, node: ast.AST) -> bool:
        """Tell whether a node is a key that is typed: a text of one word, or a constant that a file states outside the library's forms."""
        if isinstance(node, ast.Constant):
            return isinstance(node.value, str) and KEY_TEXT.match(node.value) is not None
        statements = self.index.statements_of(unit, node.id) if isinstance(node, ast.Name) else []
        return any("forms" not in statement.file.path.parts and self._is_key(statement, statement.node.value) for statement in statements)

    def _reads(self, unit: CodeUnit) -> List[ast.AST]:
        """List the reads of a unit: a lookup, a subscript, a question of membership, and a call that is given the data with a key."""
        bound = self._bound_in(unit)
        found: List[ast.AST] = []
        for node in ast.walk(unit.node):
            holder: Optional[ast.AST] = None
            keys: List[ast.AST] = []
            if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
                holder, keys = node.value, [node.slice]
            elif isinstance(node, ast.Compare) and isinstance(node.ops[0], (ast.In, ast.NotIn)):
                holder, keys = node.comparators[0], [node.left]
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute) and node.func.attr == LOOKUP_METHOD:
                    holder, keys = node.func.value, node.args[:1]
                elif len(node.args) > 1 and last_name(node.func) not in TYPE_QUESTIONS:
                    holder, keys = node.args[0], node.args[1:]
            if holder is not None and origins_of(holder, bound, self._reader) and any(self._is_key(unit, key) for key in keys):
                found.append(node)
        return found

    def found(self) -> FoundNodes:
        """Give the units that read a field of an agent's data by a typed key, each with its reads."""
        while any([self._spread(unit) for unit in self.units]):
            pass
        return {unit: nodes for unit in self.units if unit.is_function for nodes in [self._reads(unit)] if nodes}


def event_reading_units(index: CodeIndex) -> FoundNodes:
    """Give the functions that read a field of an agent's event or file by a key that they type."""
    return EventSearch(index).found()
