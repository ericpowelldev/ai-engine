"""The places that a project's code writes, and who gives them: the units that write, and what decides a write."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from typing import Dict, FrozenSet, Iterator, List, Optional, Set, Tuple

from ..rules.python_code import last_name, names_used
from ..rules.written_places import WRITING_MODE
from .code_units import CodeIndex, CodeUnit, FoundNodes
from .path_searches import PACKAGE_WRITES, PATH_LIKE_NAME, OriginReader, Origins, PathSearch, argument_parameters, bindings_in, bound_origins, origins_of, package_of

# CONSTANTS ---------------------------------------------------------------- #

# What a question about a place that is written is asked about: a path, or a name for one.
ASKED_PLACE_NAME = re.compile(r"(?:^|_)(?:destination|dir|file|folder|path|place|relative|root|target|tree)s?(?:_|$)")

# A function named for what stands against something.
DECIDER_NAME = re.compile(r"(?:^|_)(?:conflict|issue|problem|refusal)s?(?:_|$)")

# A folder of the wiring or of a module's own state, under which each module has its files.
STATE_PLACE_NAME = re.compile(r"(?:^|_)(?:data|state|wired)_\w*(?:dir|folder)$", re.IGNORECASE)

# The calls that change the disk through their receiver, or through their first arguments when they are functions of these packages.
WRITING_METHODS = frozenset({"chmod", "hardlink_to", "lchmod", "link_to", "mkdir", "rename", "rmdir", "symlink_to", "touch", "truncate", "unlink", "write", "write_bytes", "write_text", "writelines"})
WRITING_FUNCTIONS = frozenset(
    {"NamedTemporaryFile", "SpooledTemporaryFile", "TemporaryDirectory", "TemporaryFile", "chmod", "chown", "copyfile", "copyfileobj", "copymode", "copystat", "copytree", "copy2", "extract", "extractall", "fdopen", "link", "lchown", "make_archive", "makedirs", "mkdir", "mkdtemp", "mkfifo", "mkstemp", "removedirs", "rename", "renames", "rmdir", "rmtree", "symlink", "truncate", "unlink", "unpack_archive", "utime"}
)

# The functions of `os` that start another program in place of this one or beside it.
PROGRAM_START = re.compile(r"^(?:exec|spawn)[lv]\w*$|^startfile$")
STANDARD_STREAMS = frozenset({"output", "stderr", "stdout"})
OPEN_NAME = "open"
REPLACE_NAME = "replace"
WRITE_NAME = "write"
WRITING_FLAG = re.compile(r"^O_(?:APPEND|CREAT|RDWR|TRUNC|WRONLY)$")
MODE_KEYWORD = "mode"

# The most places that one call names, as a copy or a move does.
PLACES_OF_A_CALL = 2

# HELPERS ---------------------------------------------------------------- #


def opens_to_write(call: ast.Call) -> bool:
    """Tell whether a call of `open` can write: its mode says so, or is not stated as a text, or one of the flags of `os.open` does."""
    if package_of(call) == "os":
        return any(WRITING_FLAG.match(name) for argument in call.args[1:] for name in names_used(argument))
    place = 1 if isinstance(call.func, ast.Name) or package_of(call) else 0
    modes = [keyword.value for keyword in call.keywords if keyword.arg == MODE_KEYWORD] or call.args[place : place + 1]
    return any(not isinstance(mode, ast.Constant) or WRITING_MODE.search(str(mode.value)) is not None for mode in modes)


def write_places(call: ast.Call) -> Optional[List[ast.AST]]:
    """Give the expressions of the places that a call writes, moves, or removes, or None when it changes nothing on the disk. A command that a call starts can change any place, so each counts. A `write` with two values is that of a writer that takes the place first."""
    name = last_name(call.func)
    package = package_of(call)
    is_method = isinstance(call.func, ast.Attribute) and not package
    arguments = list(call.args[:PLACES_OF_A_CALL])
    if name in PACKAGE_WRITES.get(package, ()) or (package == "os" and PROGRAM_START.match(name)):
        return arguments
    if name == OPEN_NAME:
        return ([call.func.value] if is_method else arguments[:1]) if opens_to_write(call) else None
    if is_method:
        is_path_replace = name == REPLACE_NAME and len(call.args) == 1 and not call.keywords
        if name == WRITE_NAME and len(call.args) > 1:
            return arguments[:1]
        if name in WRITING_METHODS or is_path_replace:
            return None if last_name(call.func.value) in STANDARD_STREAMS else [call.func.value, *(arguments if is_path_replace or name == "rename" else ())]
    return arguments if name in WRITING_FUNCTIONS else None


def asked_in(unit: CodeUnit) -> Iterator[ast.Call]:
    """Give each call of a function whose result it tests: in a condition itself, or by a name that a condition reads."""
    conditions: List[ast.AST] = []
    for node in ast.walk(unit.node):
        if isinstance(node, (ast.Assert, ast.If, ast.IfExp, ast.While)):
            conditions.append(node.test)
        elif isinstance(node, ast.comprehension):
            conditions.extend(node.ifs)
        elif isinstance(node, ast.BoolOp):
            conditions.extend(node.values)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            conditions.append(node.operand)
    tested = {part.id for condition in conditions for part in ast.walk(condition) if isinstance(part, ast.Name)}
    bound = [value for target, value in bindings_in(unit.node) if any(isinstance(part, ast.Name) and part.id in tested for part in ast.walk(target))]
    seen: Set[int] = set()
    for expression in [*conditions, *bound]:
        for part in ast.walk(expression):
            if isinstance(part, ast.Call) and id(part) not in seen:
                seen.add(id(part))
                yield part


def asks_of_a_place(call: ast.Call) -> bool:
    """Tell whether a call is given a path or a name of one."""
    given = [*call.args, *(keyword.value for keyword in call.keywords)]
    return any(ASKED_PLACE_NAME.search(name) for argument in given for name in names_used(argument))


def decides(unit: CodeUnit) -> bool:
    """Tell whether a function answers a question: it gives true or false, or what stands against something."""
    if not unit.is_function:
        return False
    stated = unit.node.returns
    if stated is not None:
        return last_name(stated) == "bool" or DECIDER_NAME.search(unit.short_name) is not None
    returned = [node.value for node in ast.walk(unit.node) if isinstance(node, ast.Return) and node.value is not None]
    return bool(returned) and all(isinstance(value, (ast.BoolOp, ast.Compare)) or isinstance(value, ast.Constant) and isinstance(value.value, bool) or isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not) for value in returned)


def state_path_nodes(unit: CodeUnit) -> List[ast.AST]:
    """List the paths that a unit builds under the folder of the wiring or of a module's state from a name that it types or holds in a constant."""

    def is_named(node: ast.AST) -> bool:
        """Tell whether a part of a path is a text or a constant."""
        return isinstance(node, ast.Constant) and isinstance(node.value, str) or last_name(node).isupper()

    found: List[ast.AST] = []
    for node in ast.walk(unit.node) if unit.is_function else ():
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and is_named(node.right) and any(STATE_PLACE_NAME.search(name) for name in names_used(node.left)):
            found.append(node)
    return found

# CORE - WRITES ---------------------------------------------------------------- #


class WriteSearch(PathSearch):
    """The search for the functions that say where something is written: those that change the disk, and those that give the place, as an argument or as a field of an object, to one that writes there, at any distance."""

    def __init__(self, index: CodeIndex) -> None:
        super().__init__(index)
        # The units that write, each with the calls and the values by which it says where.
        self.writing: Dict[CodeUnit, Dict[int, ast.AST]] = {}
        # What a unit writes to, and what the path it gives comes from: names of its parameters.
        self.written: Dict[CodeUnit, Set[str]] = {unit: set() for unit in self.units}
        self.given: Dict[CodeUnit, Set[str]] = {unit: set() for unit in self.units}
        self.written_fields: Set[Tuple[str, str]] = set()
        self.readers = {unit: self._reader_for(unit) for unit in self.units}

    def _reader_for(self, unit: CodeUnit) -> OriginReader:
        """Give the reader of the fields that hold a path, and of the paths that the functions of the index give."""

        def reader(node: ast.AST, bound: Origins) -> Optional[FrozenSet[str]]:
            """Name the field of a class that a node reads, or what a called function makes its path from."""
            if isinstance(node, ast.Attribute) and PATH_LIKE_NAME.search(node.attr):
                fields = self.fields_read(unit, node)
                return frozenset(".".join(field) for field in fields) if fields else None
            if isinstance(node, ast.Call):
                reached = [other for other in self.index.reached_by(unit, node.func) if other in self.given]
                if reached:
                    return frozenset(origin for other in reached for name, argument in argument_parameters(other, node) if name in self.given[other] for origin in origins_of(argument, bound, reader))
            return None

        return reader

    def _places_of(self, unit: CodeUnit) -> List[ast.AST]:
        """List the expressions of the places that a unit writes to or hands on to be written to, and note that it writes."""
        places: List[ast.AST] = []
        for call in self.calls[unit]:
            stated = write_places(call)
            handed = [argument for other in self.index.reached_by(unit, call.func) if other in self.written for name, argument in argument_parameters(other, call) if name in self.written[other]]
            if stated is not None or handed:
                self.writing.setdefault(unit, {})[id(call)] = call
                places.extend([*(stated or []), *handed])
        fields = [value for field, value in self.fields_given(unit) if field in self.written_fields]
        for value in fields:
            self.writing.setdefault(unit, {})[id(value)] = value
        return places + fields

    def _spread(self, unit: CodeUnit) -> bool:
        """Note what a unit writes to and what it gives, and tell whether any of it is new."""
        reader = self.readers[unit]
        bound = bound_origins({name: frozenset({name}) for name in unit.parameters}, self.bindings[unit], reader)
        before = (unit in self.writing, len(self.written[unit]), len(self.given[unit]), len(self.written_fields))
        for place in self._places_of(unit):
            for origin in origins_of(place, bound, reader):
                holder, _dot, field = origin.rpartition(".")
                if holder:
                    self.written_fields.add((holder, field))
                else:
                    self.written[unit].add(origin)
        returned = [node.value for node in ast.walk(unit.node) if isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom))]
        self.given[unit].update(origin for value in returned for origin in origins_of(value, bound, reader) if "." not in origin)
        return before != (unit in self.writing, len(self.written[unit]), len(self.given[unit]), len(self.written_fields))

    def found(self) -> FoundNodes:
        """Give the units that say where something is written, each with the calls and the values that say it."""
        while any([self._spread(unit) for unit in self.units]):
            pass
        return {unit: list(self.writing[unit].values()) for unit in self.units if unit in self.writing}


def writing_units(index: CodeIndex) -> FoundNodes:
    """Give the units that change the disk, and those that give a place to one that writes there, at any distance, each with the calls and the values that do so."""
    return WriteSearch(index).found()


def write_deciders(index: CodeIndex, writing: FoundNodes) -> List[CodeUnit]:
    """List the functions that answer whether a place may be written or removed, or whose it is, as a function of a file that writes asks them, and those that they ask in turn."""
    found: Dict[CodeUnit, None] = {}
    files = {unit.file for unit in writing}
    waiting = [unit for unit in index.units if unit.is_function and unit.file in files]
    while waiting:
        unit = waiting.pop(0)
        for call in asked_in(unit):
            if not asks_of_a_place(call):
                continue
            for other in index.reached_by(unit, call.func):
                if decides(other) and other not in writing and other not in found:
                    found[other] = None
                    waiting.append(other)
    return list(found)
