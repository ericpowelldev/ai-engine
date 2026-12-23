"""The search of an index of code along the calls that pass a path on: what each name of a function comes from, and the fields that hold it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from typing import Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from ..rules.python_code import last_name, names_used
from .code_units import CodeIndex, CodeUnit

# TYPES ---------------------------------------------------------------- #

# What each name of a function comes from: names of parameters, or the mark of a project.
Origins = Mapping[str, FrozenSet[str]]

# A reader of the origins of a node that its shape does not give, with the names bound so far, or None to go on.
OriginReader = Callable[[ast.AST, Origins], Optional[FrozenSet[str]]]

# CONSTANTS ---------------------------------------------------------------- #

NOTHING: FrozenSet[str] = frozenset()

# What gives a path from a path: functions, methods and attributes, and the functions that only pass on what they hold.
PATH_FUNCTIONS = frozenset({"Path", "PurePath", "PurePosixPath", "abspath", "dirname", "expanduser", "expandvars", "fspath", "join", "normcase", "normpath", "realpath", "relpath", "str"})
PASSING_FUNCTIONS = frozenset({"chain", "enumerate", "filter", "iter", "list", "map", "next", "reversed", "set", "sorted", "tuple", "zip"})
LISTING_FUNCTIONS = frozenset({"glob", "iglob", "iterdir", "listdir", "rglob", "scandir", "walk"})
PATH_METHODS = frozenset({"absolute", "expanduser", "format", "joinpath", "relative_to", "resolve", "with_name", "with_stem", "with_suffix"}) | LISTING_FUNCTIONS
PATH_ATTRIBUTES = frozenset({"parent", "parents"})

# The same for names that also belong to other values, which count only as functions of their package.
PACKAGE_WRITES = {"json": {"dump"}, "os": {"popen", "remove", "replace", "system"}, "pickle": {"dump"}, "shutil": {"copy", "move"}, "sqlite3": {"connect"}, "subprocess": {"Popen", "call", "check_call", "check_output", "run"}}
DISK_PACKAGES = frozenset({"tempfile", *PACKAGE_WRITES})

# The methods that put a value into the collection they are called on.
ADDING_METHODS = frozenset({"add", "append", "appendleft", "extend", "insert", "update"})
PATH_LIKE_NAME = re.compile(r"(?:^|_)(?:dir|file|folder|path|root|tree)s?(?:_|$)")

# HELPERS - ORIGINS ---------------------------------------------------------------- #


def argument_parameters(unit: CodeUnit, call: ast.Call) -> Iterator[Tuple[str, ast.AST]]:
    """Give each argument of a call with the parameter of the called function that takes it. A starred argument goes with every parameter."""
    names = unit.parameters
    positional = list(call.args)
    if any(isinstance(argument, ast.Starred) for argument in positional):
        yield from ((name, argument) for name in names for argument in positional)
    else:
        yield from zip(names, positional)
    yield from ((keyword.arg, keyword.value) for keyword in call.keywords if keyword.arg in names)


def origins_of(node: Optional[ast.AST], bound: Origins, reader: OriginReader) -> FrozenSet[str]:
    """Give what a path expression comes from: through the parts of a path, the calls and attributes that give a path from a path, and the expressions that choose between paths."""
    if node is None:
        return NOTHING
    found = reader(node, bound)
    if found is not None:
        return found
    if isinstance(node, ast.Name):
        return bound.get(node.id, NOTHING)
    parts: List[ast.AST] = []
    if isinstance(node, ast.Attribute):
        parts = [node.value] if node.attr in PATH_ATTRIBUTES else []
    elif isinstance(node, (ast.Await, ast.FormattedValue, ast.NamedExpr, ast.Starred, ast.Subscript)):
        parts = [node.value]
    elif isinstance(node, ast.BinOp):
        parts = [node.left, node.right]
    elif isinstance(node, (ast.BoolOp, ast.JoinedStr)):
        parts = list(node.values)
    elif isinstance(node, ast.IfExp):
        parts = [node.body, node.orelse]
    elif isinstance(node, (ast.List, ast.Set, ast.Tuple)):
        parts = list(node.elts)
    elif isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
        parts = [node.elt]
    elif isinstance(node, ast.Call):
        name = last_name(node.func)
        if name in PATH_METHODS and isinstance(node.func, ast.Attribute):
            parts = [node.func.value, *node.args]
        elif name in PATH_FUNCTIONS or name in PASSING_FUNCTIONS or name in LISTING_FUNCTIONS:
            parts = list(node.args)
    return frozenset().union(*(origins_of(part, bound, reader) for part in parts)) if parts else NOTHING


def bindings_in(node: ast.AST) -> List[Tuple[ast.AST, ast.AST]]:
    """List each target that a function binds with the expression it is bound to: an assignment, a loop, a comprehension, and a `with`, and each collection with what is put into it."""
    found: List[Tuple[ast.AST, ast.AST]] = []
    for part in ast.walk(node):
        if isinstance(part, ast.Assign):
            found.extend((_collection(target), part.value) for target in part.targets)
        elif isinstance(part, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and part.value is not None:
            found.append((part.target, part.value))
        elif isinstance(part, (ast.AsyncFor, ast.For, ast.comprehension)):
            found.append((part.target, part.iter))
        elif isinstance(part, ast.withitem) and part.optional_vars is not None:
            found.append((part.optional_vars, part.context_expr))
        elif isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute) and part.func.attr in ADDING_METHODS and isinstance(part.func.value, ast.Name) and part.args:
            found.append((ast.Name(part.func.value.id, ast.Store()), part.args[-1]))
    return found


def _collection(target: ast.AST) -> ast.AST:
    """Give the collection that an assignment to one of its keys changes, or the target as it is."""
    if not isinstance(target, ast.Subscript):
        return target
    return ast.Name(target.value.id, ast.Store()) if isinstance(target.value, ast.Name) else target.value


def bound_origins(start: Origins, bindings: Sequence[Tuple[ast.AST, ast.AST]], reader: OriginReader) -> Dict[str, FrozenSet[str]]:
    """Give what each name of a function comes from, with what its parameters come from given."""
    bound = dict(start)
    changed = True
    while changed:
        changed = False
        for target, value in bindings:
            pairs = list(zip(target.elts, value.elts)) if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts) else [(target, value)]
            for bound_target, bound_value in pairs:
                origins = origins_of(bound_value, bound, reader)
                for part in ast.walk(bound_target):
                    if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store) and not origins <= bound.get(part.id, NOTHING):
                        bound[part.id] = bound.get(part.id, NOTHING) | origins
                        changed = True
    return bound


def calls_in(unit: CodeUnit) -> List[ast.Call]:
    """List the calls of a unit."""
    return [node for node in ast.walk(unit.node) if isinstance(node, ast.Call)]

# HELPERS - PACKAGES ---------------------------------------------------------------- #


def package_of(call: ast.Call) -> str:
    """Give the package that a call names before its function, such as `os` in `os.remove`, or an empty text."""
    value = call.func.value if isinstance(call.func, ast.Attribute) else None
    name = last_name(value)
    return name if name in DISK_PACKAGES else ""

# CORE - SEARCH ---------------------------------------------------------------- #


class PathSearch:
    """What a search for paths needs of an index: the calls and bindings of each unit, the classes that its names can hold, and the fields of each class."""

    def __init__(self, index: CodeIndex) -> None:
        self.index = index
        self.units = index.units
        self.calls = {unit: calls_in(unit) for unit in self.units}
        self.bindings = {unit: bindings_in(unit.node) for unit in self.units}
        self.class_fields: Dict[str, List[str]] = {}
        for file in index.files.values():
            for node in ast.walk(file.tree):
                if isinstance(node, ast.ClassDef):
                    stated = [part.target.id for part in node.body if isinstance(part, ast.AnnAssign) and isinstance(part.target, ast.Name)]
                    self.class_fields[node.name] = [*stated, *(name for name in _fields_set_in(node) if name not in stated)]
        self.types = {unit: self._types_in(unit) for unit in self.units}

    def _classes_named(self, annotation: Optional[ast.AST]) -> Set[str]:
        """Give the classes that an annotation names, one written as a text included."""
        if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
            return {annotation.value} & set(self.class_fields)
        return {name for name in names_used(annotation) if name in self.class_fields} if annotation is not None else set()

    def _types_in(self, unit: CodeUnit) -> Dict[str, Set[str]]:
        """Give the names of the classes that each name of a unit can hold, as its annotation or the function that gives it states."""
        found: Dict[str, Set[str]] = {}
        stated = unit.node.args if unit.is_function else None
        for argument in (*stated.posonlyargs, *stated.args, *stated.kwonlyargs) if stated else ():
            found[argument.arg] = self._classes_named(argument.annotation)
        if unit.holder is not None:
            found["self"] = {unit.holder.name}
        for target, value in self.bindings[unit]:
            if isinstance(value, ast.Call):
                classes = {last_name(value.func)} & set(self.class_fields)
                classes.update(name for other in self.index.reached_by(unit, value.func) for name in self._classes_named(other.node.returns))
                for part in ast.walk(target):
                    if isinstance(part, ast.Name):
                        found.setdefault(part.id, set()).update(classes)
        return found

    def fields_read(self, unit: CodeUnit, node: ast.AST) -> Set[Tuple[str, str]]:
        """Give the fields, each as a class and a name, that an attribute of a name of a unit can be."""
        if not isinstance(node, ast.Attribute) or not isinstance(node.value, ast.Name):
            return set()
        return {(name, node.attr) for name in self.types[unit].get(node.value.id, ()) if node.attr in self.class_fields[name]}

    def fields_given(self, unit: CodeUnit) -> Iterator[Tuple[Tuple[str, str], ast.AST]]:
        """Give each field that a unit gives a value, with the value: by making an object of a class, and by setting a field of an object."""
        for call in self.calls[unit]:
            name = last_name(call.func)
            if name in self.class_fields:
                yield from (((name, field), value) for field, value in zip(self.class_fields[name], call.args))
                yield from (((name, keyword.arg), keyword.value) for keyword in call.keywords if keyword.arg)
        for target, value in self.bindings[unit]:
            yield from ((field, value) for field in self.fields_read(unit, target))


def _fields_set_in(node: ast.ClassDef) -> List[str]:
    """List the fields that the methods of a class set on their own object."""
    targets = (target for part in ast.walk(node) for target, _value in ([(part, part)] if isinstance(part, ast.Attribute) and isinstance(part.ctx, ast.Store) else []))
    return list(dict.fromkeys(target.attr for target in targets if last_name(target.value) == "self"))
