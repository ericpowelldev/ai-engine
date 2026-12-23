"""The audit `restated_defaults`: each place where code types a value of its own for an option that a module declares, as the fallback of a read or as the default itself typed again. The default is stated in the module's declaration, and code reads it from there."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .findings import Finding
from .files import relative_name
from .python_code import last_name, named_constants, parse_python, value_of
from .python_scopes import scope_nodes, scopes_of, shared_constants

# TYPES ---------------------------------------------------------------- #

# Each option by its name, with the default of each place in the declaration that has the name.
Defaults = Dict[str, List[Any]]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "restated_defaults"

# The calls of a mapping that read a key and take a fallback.
READING_CALLS = ("get", "pop", "setdefault")
ATTRIBUTE_READER = "getattr"

# The start of the name of a constant that holds a default, such as `DEFAULT_WAIT_SECONDS`.
DEFAULT_PREFIX = "default_"

FALLBACK_MESSAGE = "types a fallback for the option {option}, whose default is stated in the module's declaration"
REPEAT_MESSAGE = "types the default of the option {option} again, which is stated in the module's declaration"

# HELPERS ---------------------------------------------------------------- #


def declared_defaults(options: Mapping[str, Any]) -> Defaults:
    """Give each option of a declaration by its own name, those inside a group or an object value included."""
    found: Defaults = {}
    for name, value in options.items():
        found.setdefault(name, []).append(value)
        for inner, defaults in (declared_defaults(value) if isinstance(value, dict) else {}).items():
            found.setdefault(inner, []).extend(defaults)
    return found


class OptionReader:
    """The reading of one scope: which expressions read an option, by its key or through a name that holds the value read."""

    def __init__(self, scope: ast.AST, defaults: Defaults, constants: Mapping[str, Any]) -> None:
        self.nodes = list(scope_nodes(scope))
        self.defaults = defaults
        self.constants = constants
        self.held: Dict[str, str] = {}
        for node in self.nodes:
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
                option = self.option_read(node.value)
                for target in (node.targets if isinstance(node, ast.Assign) else [node.target]) if option else []:
                    self.held.setdefault(last_name(target), option)

    def option_of_key(self, key: ast.AST) -> str:
        """Give the option that a key names, as a text or through a constant, or an empty text."""
        value = value_of(key, self.constants)
        return value if isinstance(value, str) and value in self.defaults else ""

    def option_read(self, node: Optional[ast.AST]) -> str:
        """Give the option that an expression reads, or an empty text."""
        if isinstance(node, ast.Call) and last_name(node.func) in READING_CALLS and node.args:
            return self.option_of_key(node.args[0])
        if isinstance(node, ast.Call) and last_name(node.func) == ATTRIBUTE_READER and len(node.args) > 1:
            return self.option_of_key(node.args[1])
        if isinstance(node, ast.Subscript):
            return self.option_of_key(node.slice)
        return self.held.get(node.id, "") if isinstance(node, ast.Name) else ""

    def is_stated(self, node: Optional[ast.AST]) -> bool:
        """Tell whether an expression states a value of its own. An empty value of any type states none."""
        return bool(value_of(node, self.constants))

    def asks_about(self, test: ast.AST, option: str) -> bool:
        """Tell whether a condition asks about an option: its key, its value, or a name that holds the value."""
        return any(self.option_read(node) == option or self.option_of_key(node) == option for node in ast.walk(test))

# CORE - FALLBACKS ---------------------------------------------------------------- #


def call_fallback(node: ast.AST, reader: OptionReader) -> str:
    """Give the option for which a read types a fallback, as `options.get("wait", 5)` does, or an empty text."""
    option = reader.option_read(node) if isinstance(node, ast.Call) else ""
    place = 2 if option and last_name(node.func) == ATTRIBUTE_READER else 1
    fallbacks = [*node.args[place:], *(keyword.value for keyword in node.keywords)] if option else []
    return option if any(map(reader.is_stated, fallbacks)) else ""


def choice_fallback(node: ast.AST, reader: OptionReader) -> str:
    """Give the option for which an expression chooses between the value read and a typed one, as `options["wait"] or 5` does, or an empty text."""
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and reader.is_stated(node.values[-1]):
        return next(filter(None, map(reader.option_read, node.values[:-1])), "")
    if isinstance(node, ast.IfExp):
        for read, typed in ((node.body, node.orelse), (node.orelse, node.body)):
            option = reader.option_read(read)
            if option and reader.is_stated(typed) and reader.asks_about(node.test, option):
                return option
    return ""


def typed_assignments(statements: Sequence[ast.stmt], reader: OptionReader) -> List[str]:
    """List the names to which some statements give a typed value."""
    return [last_name(target) for node in statements if isinstance(node, ast.Assign) and reader.is_stated(node.value) for target in node.targets]


def statement_fallback(node: ast.AST, reader: OptionReader) -> str:
    """Give the option for which a statement replaces the value read by a typed one, in an `if` that asks about it or where the read fails, or an empty text."""
    if isinstance(node, ast.If):
        held = [reader.held.get(name, "") for name in typed_assignments(node.body, reader)]
        return next((option for option in held if option and reader.asks_about(node.test, option)), "")
    if isinstance(node, ast.Try):
        read = {last_name(target) for part in node.body if isinstance(part, ast.Assign) and reader.option_read(part.value) for target in part.targets}
        assigned = next((reader.held.get(name, "") for handler in node.handlers for name in typed_assignments(handler.body, reader) if name in read), "")
        returned = next(filter(None, (reader.option_read(part.value) for part in node.body if isinstance(part, ast.Return))), "")
        returns_typed = any(isinstance(part, ast.Return) and reader.is_stated(part.value) for handler in node.handlers for part in handler.body)
        return assigned or (returned if returns_typed else "")
    return ""

# CORE - REPEATS ---------------------------------------------------------------- #


def named_values(node: ast.AST, constants: Mapping[str, Any]) -> List[Tuple[str, ast.AST]]:
    """List each name that a node gives a value: an assigned name, a key of an object, an argument by its name, and an argument of a function with its default."""
    if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
        return [(last_name(target).lower().lstrip("_"), node.value) for target in (node.targets if isinstance(node, ast.Assign) else [node.target])]
    if isinstance(node, ast.Dict):
        return [(str(value_of(key, constants)), value) for key, value in zip(node.keys, node.values) if key is not None]
    if isinstance(node, ast.keyword) and node.arg:
        return [(node.arg, node.value)]
    if isinstance(node, ast.arguments):
        positional = [*node.posonlyargs, *node.args]
        pairs = [*zip(positional[len(positional) - len(node.defaults) :], node.defaults), *zip(node.kwonlyargs, node.kw_defaults)]
        return [(argument.arg, value) for argument, value in pairs if value is not None]
    return []


def repeated_option(name: str, value: ast.AST, defaults: Defaults, constants: Mapping[str, Any]) -> str:
    """Give the option of which a named value is the default typed again, or an empty text. An empty value and a plain yes or no say too little to be one."""
    option = name if name in defaults else name[len(DEFAULT_PREFIX) :] if name.startswith(DEFAULT_PREFIX) else ""
    typed = value_of(value, {}) if option in defaults else None
    if not typed or typed is True:
        return ""
    return option if any(type(default) is type(typed) and default == typed for default in defaults[option]) else ""

# CORE - RESTATED DEFAULTS ---------------------------------------------------------------- #


def file_problems(tree: ast.Module, defaults: Defaults, constants: Mapping[str, Any]) -> List[Tuple[int, str]]:
    """List the lines of one file that type a fallback for an option, or its default again, each option once for a line."""
    known = {**constants, **named_constants(tree)}
    found: Dict[Tuple[int, str], str] = {}
    for scope in scopes_of(tree):
        reader = OptionReader(scope, defaults, known)
        for node in reader.nodes:
            option = call_fallback(node, reader) or choice_fallback(node, reader) or statement_fallback(node, reader)
            if option:
                found[(node.lineno, option)] = FALLBACK_MESSAGE.format(option=option)
            for name, value in named_values(node, known):
                repeated = repeated_option(name, value, defaults, known)
                if repeated:
                    found.setdefault((value.lineno, repeated), REPEAT_MESSAGE.format(option=repeated))
    return sorted((line, message) for (line, _option), message in found.items())


def restated_default_findings(files: Sequence[Path], folder: Path, options: Mapping[str, Any], constant_files: Sequence[Path] = ()) -> List[Finding]:
    """Report each line of the Python files that states a value for one of the options, given as a declaration holds them with their defaults, with each path relative to the folder. An option's key is also read through a constant of the files or of the constant files, those of the library."""
    defaults = declared_defaults(options)
    constants = shared_constants([*constant_files, *files]) if defaults else {}
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), line, message)
        for path in (files if defaults else ())
        for line, message in file_problems(parse_python(path), defaults, constants)
    ]
