"""The functions and constants of code whose texts are handed to an agent, found by following each handed value back to the texts that it is made of."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from typing import Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Set, Tuple

from .code_searches import PROBLEM_PART, is_said
from .code_units import CodeIndex, CodeUnit, FoundNodes
from .path_searches import PathSearch, argument_parameters
from ..rules.python_code import last_name

# TYPES ---------------------------------------------------------------- #

# An expression with the unit that holds it, and what each parameter of that unit was given by the call that led there.
Given = Tuple[ast.AST, CodeUnit, "Frame"]
# What the parameters of a unit were given, or None where any caller can have led there.
Frame = Optional[Mapping[str, Given]]

# CONSTANTS ---------------------------------------------------------------- #

# The parameters of a form's builder that take a text which an agent reads.
TEXT_PARAMETERS = frozenset({"body", "description", "line", "text"})
BUILDER_START = "build_"
# The function of a watcher, which returns the message that the agent gets, and the parameter that tells it apart.
WATCH_NAME = "watch"
WATCH_PARAMETER = "wired_folder"
# The calls outside the index whose result is made of the texts of what they are called on and given.
TEXT_CALLS = frozenset({"capitalize", "chain", "dedent", "dumps", "format", "get", "items", "join", "list", "lower", "lstrip", "map", "replace", "reversed", "rstrip", "sorted", "split", "splitlines", "str", "strip", "title", "tuple", "upper", "values"})
PRINT_NAME = "print"
# What makes a method be read as a field.
PROPERTY_DECORATORS = frozenset({"cached_property", "property"})
# The writer of the wired folder, and its method that writes a file: what the wiring of a brand writes is read by its agent.
WRITER_NAME = "writer"
WRITE_NAME = "write"
FILE_KEYWORD = "file"
ERROR_STREAM_PART = "err"

# HELPERS ---------------------------------------------------------------- #


def nodes_that_handle_errors(unit: CodeUnit) -> Set[int]:
    """Give the ids of the nodes inside the handlers of errors of a unit."""
    return {id(node) for part in ast.walk(unit.node) if isinstance(part, ast.ExceptHandler) for node in ast.walk(part)}


def returned_values(unit: CodeUnit) -> List[ast.AST]:
    """List the values that a function returns or yields outside its handling of errors, without the parts of a returned group that are named for problems."""
    handled = nodes_that_handle_errors(unit)
    values = [node.value for node in ast.walk(unit.node) if isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom)) and node.value is not None and id(node) not in handled]
    return [part for value in values for part in (value.elts if isinstance(value, ast.Tuple) else [value]) if not PROBLEM_PART.search(last_name(part))]


def parts_of(node: ast.AST) -> List[ast.AST]:
    """List the expressions that the text of an expression is made of, for one that names nothing."""
    if isinstance(node, (ast.Await, ast.FormattedValue, ast.NamedExpr, ast.Starred, ast.Subscript)):
        return [node.value]
    if isinstance(node, ast.BinOp):
        return [node.left, node.right]
    if isinstance(node, (ast.BoolOp, ast.JoinedStr)):
        return list(node.values)
    if isinstance(node, ast.IfExp):
        return [node.body, node.orelse]
    if isinstance(node, (ast.List, ast.Set, ast.Tuple)):
        return list(node.elts)
    if isinstance(node, ast.Dict):
        return list(node.values)
    if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
        return [node.elt, *(generator.iter for generator in node.generators)]
    if isinstance(node, ast.DictComp):
        return [node.value, *(generator.iter for generator in node.generators)]
    return []


# CORE - SEARCH ---------------------------------------------------------------- #


class TextSearch(PathSearch):
    """The search for the texts that reach an agent: from each place that hands one, back through names, parameters, results, fields, and constants."""

    def __init__(self, index: CodeIndex, is_form: Callable[[CodeUnit], bool], is_wiring: Callable[[CodeUnit], bool]) -> None:
        super().__init__(index)
        self.is_form = is_form
        self.is_wiring = is_wiring
        self.imports = index.imported
        self.callers: Dict[CodeUnit, List[Tuple[CodeUnit, ast.Call]]] = {}
        for unit in self.units:
            for call in self.calls[unit]:
                for other in index.reached_by(unit, call.func):
                    self.callers.setdefault(other, []).append((unit, call))
        self.properties: Dict[str, List[CodeUnit]] = {}
        for unit in self.units:
            if unit.is_function and PROPERTY_DECORATORS & {last_name(decorator) for decorator in unit.node.decorator_list}:
                self.properties.setdefault(unit.short_name, []).append(unit)
        self.found: Dict[CodeUnit, Dict[int, ast.AST]] = {}
        self.seen: Set[Tuple[CodeUnit, int, Optional[FrozenSet[Tuple[str, int]]]]] = set()

    def handed(self) -> Iterator[Tuple[CodeUnit, ast.AST]]:
        """Give each expression that is handed to an agent: a text given to the builder of a handed form, what the wiring of a brand writes into the wired folder or prints outside its handling of errors, and the message of a watcher."""
        for unit in self.units:
            if unit.short_name == WATCH_NAME and WATCH_PARAMETER in unit.parameters:
                yield from ((unit, value) for value in returned_values(unit))
            handled = nodes_that_handle_errors(unit)
            for call in self.calls[unit]:
                for other in self.index.reached_by(unit, call.func):
                    if other.short_name.startswith(BUILDER_START) and self.is_form(other):
                        yield from ((unit, argument) for name, argument in argument_parameters(other, call) if name in TEXT_PARAMETERS)
                if self.is_wiring(unit) and last_name(call.func) == WRITE_NAME and last_name(getattr(call.func, "value", None)) == WRITER_NAME:
                    yield from ((unit, argument) for argument in call.args[1:2])
                is_error = any(keyword.arg == FILE_KEYWORD and ERROR_STREAM_PART in last_name(keyword.value) for keyword in call.keywords)
                if self.is_wiring(unit) and last_name(call.func) == PRINT_NAME and id(call) not in handled and not is_error:
                    yield from ((unit, argument) for argument in call.args)

    def follow(self, node: ast.AST, unit: CodeUnit, frame: Frame) -> None:
        """Note each text that an expression of a unit is made of."""
        key = (unit, id(node), None if frame is None else frozenset((name, id(given[0])) for name, given in frame.items()))
        if key in self.seen:
            return
        self.seen.add(key)
        if is_said(node):
            self.found.setdefault(unit, {})[id(node)] = node
        elif isinstance(node, ast.Name):
            self._follow_name(node.id, unit, frame)
        elif isinstance(node, ast.Attribute):
            self._follow_attribute(node, unit, frame)
        elif isinstance(node, ast.Call):
            self._follow_call(node, unit, frame)
        else:
            for part in parts_of(node):
                self.follow(part, unit, frame)

    def _follow_name(self, name: str, unit: CodeUnit, frame: Frame) -> None:
        """Follow a name to what the unit binds it to, to what its callers give the parameter, or to the constant of its file or of the file it is brought from."""
        bound = [value for target, value in self.bindings[unit] if unit.is_function and name in {part.id for part in ast.walk(target) if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store)}]
        for value in bound:
            self.follow(value, unit, frame)
        if name in unit.parameters:
            for given in self._given_to(name, unit, frame):
                self.follow(*given)
        elif not bound:
            for statement in self.index.statements_of(unit, name):
                if statement.node is not unit.node and getattr(statement.node, "value", None) is not None:
                    self.follow(statement.node.value, statement, None)

    def _given_to(self, name: str, unit: CodeUnit, frame: Frame) -> List[Given]:
        """Give what a parameter was given: by the call that led here, or else by every caller."""
        if frame is not None:
            return [frame[name]] if name in frame else []
        return [(argument, caller, None) for caller, call in self.callers.get(unit, []) for parameter, argument in argument_parameters(unit, call) if parameter == name]

    def _follow_attribute(self, node: ast.Attribute, unit: CodeUnit, frame: Frame) -> None:
        """Follow a constant of a brought file, a field of an object to what gives the field a value, or the one property of its name to what it returns."""
        statements = self.index.statements_of(unit, node.attr, node.value)
        for statement in statements:
            self.follow(statement.node.value, statement, None)
        stated = {(holder, node.attr) for holder in self._classes_of(unit) if node.attr in self.class_fields[holder]}
        fields = self.fields_read(unit, node) or (stated if len(stated) == 1 else set())
        for other in self.units if fields else ():
            for field, value in self.fields_given(other):
                if field in fields:
                    self.follow(value, other, None)
        named = self.properties.get(node.attr, [])
        if len(named) == 1 and not statements and not fields:
            for value in returned_values(named[0]):
                self.follow(value, named[0], {})

    def _classes_of(self, unit: CodeUnit) -> Set[str]:
        """Give the names of the classes that the file of a unit states or imports, or that a file which it imports states."""
        imported = {alias.asname or alias.name for node in ast.walk(unit.file.tree) if isinstance(node, ast.ImportFrom) for alias in node.names}
        files = [unit.file, *(self.index.files[path] for path in self.imports[unit.file.path])]
        stated = {node.name for file in files for node in file.tree.body if isinstance(node, ast.ClassDef)}
        return (imported | stated) & set(self.class_fields)

    def _follow_call(self, call: ast.Call, unit: CodeUnit, frame: Frame) -> None:
        """Follow a call to what the called function returns, also a function given as a parameter, or through what a call that makes a text is given."""
        reached = [(other, call) for other in self.index.reached_by(unit, call.func)]
        if isinstance(call.func, ast.Name) and call.func.id in unit.parameters:
            for given, holder, _frame in self._given_to(call.func.id, unit, frame):
                if isinstance(given, ast.Lambda):
                    self.follow(given.body, holder, None)
                else:
                    reached.extend((other, call) for other in self.index.reached_by(holder, given))
        for other, made in reached:
            given = {name: (argument, unit, frame) for name, argument in argument_parameters(other, made)}
            for value in returned_values(other) if other.is_function else ():
                self.follow(value, other, given)
        if not reached and last_name(call.func) in TEXT_CALLS:
            for part in [*([call.func.value] if isinstance(call.func, ast.Attribute) else []), *call.args, *(keyword.value for keyword in call.keywords)]:
                self.follow(part, unit, frame)


def handed_text_units(index: CodeIndex, is_form: Callable[[CodeUnit], bool], is_wiring: Callable[[CodeUnit], bool]) -> FoundNodes:
    """Give the functions and constants that state a text which is handed to an agent, each with its texts, in the order of the code."""
    search = TextSearch(index, is_form, is_wiring)
    for unit, node in search.handed():
        search.follow(node, unit, None)
    return {unit: list(search.found[unit].values()) for unit in search.units if unit in search.found}
