"""What several audits read from Python code: each import with the files it reaches, the files that a call loads by a path, and the values of named constants."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import importlib.util
import io
import operator
import os
import re
import sys
import sysconfig
import tokenize
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ImportedName:
    """One name that a file imports: its line, the parts of the dotted name, the leading dots of a relative import, the members taken from it, whether only a type checker reads the import, and whether the file states what happens where the import fails."""

    line: int
    parts: Tuple[str, ...]
    level: int = 0
    members: Tuple[str, ...] = ()
    is_type_only: bool = False
    is_guarded: bool = False

# CONSTANTS ---------------------------------------------------------------- #

PYTHON_SUFFIX = ".py"
PYTHON_SUFFIXES = (PYTHON_SUFFIX,)
PACKAGE_FILE_NAME = "__init__.py"
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)

# The calls that import a module by the text of its name.
IMPORT_CALLS = ("import_module", "__import__")

# The calls that load a Python file by its path.
FILE_LOADERS = ("import_module_file", "load_python_file", "run_path", "spec_from_file_location")

IMPORT_ERRORS = ("ImportError", "ModuleNotFoundError")
TYPE_CHECKING_NAME = "TYPE_CHECKING"
VERSION_NAME = "version_info"

# The operators of a value that code writes as a sum or a product, such as `6 * 3600`.
ARITHMETIC = {ast.Add: operator.add, ast.Mult: operator.mul, ast.Sub: operator.sub}
KEY_METHODS = frozenset({"get", "pop", "setdefault"})
PATH_CALLS = frozenset({"join", "joinpath", "Path", "PurePath", "PurePosixPath"})

# Stands in a text for a value that an f-string fills in.
HOLE = "{}"
WORD_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# The origins of a module that is part of Python itself and has no file.
FILELESS_ORIGINS = ("built-in", "frozen")
INSTALLED_PACKAGES_FOLDER = "site-packages"
# The modules of the standard library that Python has on some systems only, so that the others cannot find them.
SYSTEM_MODULES = frozenset("_winapi crypt curses fcntl grp msvcrt nis nt ossaudiodev posix pty pwd readline resource spwd syslog termios tty winreg winsound".split())

# A name that a runner or the language calls, which needs no docstring.
UNTITLED_METHOD_PATTERN = re.compile(r"^(test|setUp|tearDown|__)")
BLOCK_FIELDS = ("body", "orelse", "finalbody")
OWN_OBJECTS = ("cls", "self")
SEPARATOR_MARK = "-" * 8

# HELPERS ---------------------------------------------------------------- #


def last_name(node: Optional[ast.AST]) -> str:
    """Give the name of a name or an attribute, `c` for `a.b.c`, or an empty text for any other node."""
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else ""


def names_used(node: ast.AST) -> List[str]:
    """List the names and the attributes that a node uses."""
    return [name for name in map(last_name, ast.walk(node)) if name]


def _leading_text(node: ast.AST, constants: Mapping[str, Any]) -> Tuple[str, bool]:
    """Give the text that a text expression starts with, as far as the file states it, and whether that is the whole text."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _leading_text(node.left, constants)[0], False
    if isinstance(node, ast.JoinedStr):
        first = node.values[0] if node.values else None
        return (first.value, False) if isinstance(first, ast.Constant) else ("", False)
    value = constants.get(node.id) if isinstance(node, ast.Name) else getattr(node, "value", None) if isinstance(node, ast.Constant) else None
    return (value, True) if isinstance(value, str) else ("", False)


def _called_import(call: ast.Call, constants: Mapping[str, Any]) -> Tuple[str, ...]:
    """Give the parts of the absolute name that a call imports, as far as the file states them, or none for any other call."""
    if last_name(call.func) not in IMPORT_CALLS or not call.args:
        return ()
    text, is_whole = _leading_text(call.args[0], constants)
    stated = text if is_whole else text.rpartition(".")[0]
    return tuple(stated.split(".")) if stated and not stated.startswith(".") else ()


def _states_import_failure(node: ast.Try) -> bool:
    """Tell whether a `try` handles an import that fails."""
    return any(set(names_used(handler.type)) & set(IMPORT_ERRORS) for handler in node.handlers if handler.type is not None)


@lru_cache(maxsize=None)
def function_labels(tree: ast.Module) -> Mapping[int, str]:
    """Give, for each node of a file by its id, what holds it as a message shows it: the innermost function around it, or the file's top level. It is worked out once for each tree."""
    found: Dict[int, str] = {}
    waiting: List[Tuple[ast.AST, str]] = [(tree, "the top level of the file")]
    while waiting:
        node, label = waiting.pop()
        found[id(node)] = label
        inner = f"the function {node.name}" if isinstance(node, FUNCTION_NODES) else label
        waiting.extend((child, inner) for child in ast.iter_child_nodes(node))
    return found


@lru_cache(maxsize=None)
def parse_text(text: str) -> ast.Module:
    """Parse a Python text, once for each text. Every caller gets the same tree, so none may change it. Raises SyntaxError or ValueError for a text that is no Python."""
    return ast.parse(text)


def parse_python(path: Path) -> ast.Module:
    """Parse a Python file into the tree that `parse_text` shares, giving an empty module when it cannot be read or parsed."""
    try:
        return parse_text(Path(path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return parse_text("")


@lru_cache(maxsize=None)
def nodes_of(tree: ast.AST) -> Tuple[ast.AST, ...]:
    """List every node of a tree that no caller changes, in the order of `ast.walk`, once for each tree."""
    return tuple(ast.walk(tree))


@lru_cache(maxsize=None)
def docstring_nodes(tree: ast.AST) -> FrozenSet[int]:
    """Give the ids of the string nodes that are docstrings, which are text and not values, once for each tree."""
    holders = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    found: Set[int] = set()
    for node in nodes_of(tree):
        first = node.body[0] if isinstance(node, holders) and node.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            found.add(id(first.value))
    return frozenset(found)


def is_library_module(name: str) -> bool:
    """Tell whether a top-level module is of the standard library: by Python's own list, or, on a version of Python without the list, by its name or by where it lives."""
    listed = getattr(sys, "stdlib_module_names", None)
    if listed is not None:
        return name in listed
    if name in SYSTEM_MODULES:
        return True
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return False
    origin = spec.origin if spec is not None else None
    if name in sys.builtin_module_names or origin in FILELESS_ORIGINS:
        return True
    library = os.path.realpath(sysconfig.get_paths()["stdlib"]) + os.sep
    place = os.path.realpath(origin) if origin else ""
    return place.startswith(library) and INSTALLED_PACKAGES_FOLDER not in Path(place[len(library):]).parts


def python_texts(path: Path, lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the lines of a Python file's docstrings and the text of its comments."""
    tree = parse_python(path)
    skipped = docstring_nodes(tree)
    found = [(number, lines[number - 1]) for node in nodes_of(tree) if id(node) in skipped for number in range(node.lineno, (node.end_lineno or node.lineno) + 1)]
    try:
        found.extend((number, comment) for number, comment in comments_in("\n".join(lines) + "\n") if SEPARATOR_MARK not in comment)
    except (tokenize.TokenError, SyntaxError):
        return sorted(set(found))
    return sorted(set(found))


def text_of(node: ast.AST, known: Dict[str, str]) -> str:
    """Give the text of a string or of an f-string, with each value that is no known constant as a hole, or an empty text for any other node."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else ""
    if not isinstance(node, ast.JoinedStr):
        return ""
    return "".join(text_of(piece, known) if isinstance(piece, ast.Constant) else known.get(getattr(getattr(piece, "value", None), "id", ""), HOLE) for piece in node.values)


def comments_in(source: str) -> Iterator[Tuple[int, str]]:
    """Yield the line and the text of each comment of a Python source. Raises SyntaxError or TokenError where the source cannot be read into tokens."""
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    yield from ((token.start[0], token.string) for token in tokens if token.type == tokenize.COMMENT)

# CORE - VALUES ---------------------------------------------------------------- #


def value_of(node: Optional[ast.AST], constants: Mapping[str, Any]) -> Any:
    """Give the value that an expression states: a literal, a sum or a product of literals, or a constant of the mapping by its name. Anything else, and None itself, gives None."""
    if isinstance(node, (ast.Name, ast.Attribute)):
        return constants.get(last_name(node))
    if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
        left, right = value_of(node.left, constants), value_of(node.right, constants)
        both_numbers = all(isinstance(value, (int, float)) for value in (left, right))
        return ARITHMETIC[type(node.op)](left, right) if both_numbers else None
    try:
        return ast.literal_eval(node) if node is not None else None
    except (ValueError, TypeError, SyntaxError):
        return None


def named_constants(tree: ast.Module) -> Dict[str, Any]:
    """Give the stated value of each name that a file assigns once at its top level."""
    found: Dict[str, Any] = {}
    repeated = set()
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        for target in (target for target in targets if isinstance(target, ast.Name)):
            repeated.update({target.id} & set(found))
            found[target.id] = value_of(node.value, found)
    return {name: value for name, value in found.items() if value is not None and name not in repeated}

# CORE - IMPORTS ---------------------------------------------------------------- #


def _walk_imports(node: ast.AST, constants: Mapping[str, Any], is_type_only: bool, is_guarded: bool) -> Iterator[ImportedName]:
    """Give each import under a node, with what the `if` and the `try` around it say of it."""
    if isinstance(node, ast.Import):
        yield from (ImportedName(node.lineno, tuple(alias.name.split(".")), 0, (), is_type_only, is_guarded) for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        yield ImportedName(node.lineno, tuple((node.module or "").split(".")) if node.module else (), node.level, tuple(alias.name for alias in node.names), is_type_only, is_guarded)
    elif isinstance(node, ast.Call) and _called_import(node, constants):
        yield ImportedName(node.lineno, _called_import(node, constants), 0, (), is_type_only, is_guarded)
    asks_type_checker = isinstance(node, ast.If) and last_name(node.test) == TYPE_CHECKING_NAME
    asks_version = isinstance(node, ast.If) and VERSION_NAME in names_used(node.test)
    handles_failure = isinstance(node, ast.Try) and _states_import_failure(node)
    for field, value in ast.iter_fields(node):
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, ast.AST):
                in_body = field == "body"
                yield from _walk_imports(child, constants, is_type_only or (asks_type_checker and in_body), is_guarded or asks_version or (handles_failure and in_body))


@lru_cache(maxsize=None)
def imports_of(tree: ast.Module) -> Tuple[ImportedName, ...]:
    """List each import of a file, those inside a function and those by a call with a stated name included, once for each tree."""
    return tuple(_walk_imports(tree, named_constants(tree), False, False))


def import_base(name: ImportedName, file: Path) -> Path:
    """Give the folder or the file, without its suffix, that a relative import names."""
    folder = file.parent
    for _step in range(name.level - 1):
        folder = folder.parent
    return folder.joinpath(*name.parts)


def _code_file(place: Path) -> Optional[Path]:
    """Give the Python file of a place named without its suffix, or of a package, or None."""
    return next((path for path in (place.with_name(place.name + PYTHON_SUFFIX), place / PACKAGE_FILE_NAME) if path.is_file()), None)


def imported_files(name: ImportedName, file: Path, roots: Sequence[Path]) -> Dict[str, Path]:
    """Give the Python files that an import of a file reaches, each by the member that names it, or by an empty text for the file that the whole name stands for. An absolute name is searched from the roots in order."""
    if not name.parts and not name.level:
        return {}
    for base in [import_base(name, file)] if name.level else [Path(root).joinpath(*name.parts) for root in roots]:
        members = {member: path for member in name.members for path in [_code_file(base / member)] if path is not None}
        whole = _code_file(base)
        if whole is not None or members:
            return {**({"": whole} if whole is not None else {}), **members}
    return {}

# CORE - LOADED FILES ---------------------------------------------------------------- #


def loaded_path_pieces(call: ast.AST, assigned: Mapping[str, ast.AST]) -> List[ast.AST]:
    """List, in the order of the code, the names and texts of the path that a call gives to a loader of files, with each name that the file assigns replaced by what it stands for once, or none for any other node."""
    if not isinstance(call, ast.Call) or last_name(call.func) not in FILE_LOADERS:
        return []
    pieces: List[ast.AST] = []
    for argument in call.args:
        for node in _in_code_order(argument):
            stands_for = assigned.get(node.id) if isinstance(node, ast.Name) else None
            pieces.extend(_in_code_order(stands_for) if stands_for is not None else [node])
    return pieces


def _in_code_order(node: ast.AST) -> List[ast.AST]:
    """List the names, attributes, and texts of an expression in the order they are written."""
    if isinstance(node, (ast.Name, ast.Constant)):
        return [node]
    found = [piece for child in ast.iter_child_nodes(node) for piece in _in_code_order(child)]
    return found + [node] if isinstance(node, ast.Attribute) else found


def assigned_expressions(tree: ast.Module) -> Dict[str, ast.AST]:
    """Give the expression of each name that a file assigns at its top level."""
    return {target.id: node.value for node in tree.body if isinstance(node, ast.Assign) for target in node.targets if isinstance(target, ast.Name)}
