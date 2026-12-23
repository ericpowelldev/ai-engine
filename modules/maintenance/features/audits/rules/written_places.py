"""The places that code works out and writes: where a path starts, what a call writes, and the folder of the engine."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional

from .python_code import last_name

# CONSTANTS ---------------------------------------------------------------- #

WRITING_MODE = re.compile(r"[wax+]")
HOME_VARIABLES = ("HOME", "USERPROFILE")
HOME_MARK = "~"
EXPAND_CALL = "expanduser"

# The absolute paths that a write is judged for: from the root or a drive, and from the home folder.
ABSOLUTE_PATTERN = re.compile(r"(?:/(?!dev/null)[\w.]|~|[A-Za-z]:[\\/])")
PATH_BUILDERS = ("Path", "PurePath", "join", "joinpath", "abspath", "realpath", "resolve", "expanduser", "str", "fspath")

# The calls that change the disk: those of a path, which act on it, and those that take the paths as arguments.
PATH_WRITES = ("write_text", "write_bytes", "mkdir", "touch", "unlink", "rmdir", "rename", "replace", "symlink_to", "hardlink_to", "chmod")
WRITE_FUNCTIONS = ("makedirs", "mkdir", "remove", "unlink", "rename", "replace", "rmdir", "symlink", "chmod", "copy", "copy2", "copyfile", "copytree", "move", "rmtree", "write_whole")
WRITE_MODULES = ("os", "shutil")
OPEN_CALL = "open"

# The most expressions that are followed from a path to its first text, so that names that stand for each other end.
MAX_STEPS = 20

# The names by which code reaches the folder of the engine that runs, or of the session: the constant, the variable, and the function that takes a given folder as its second argument.
ROOT_CONSTANT = "ENGINE_ROOT"
ROOT_VARIABLES = frozenset({"ENGINE_ROOT", "ENGINE_ROOT_VARIABLE"})
ROOT_FUNCTION = "script_engine_root"
LOOKUP_CALLS = frozenset({"get", "getenv"})
OWN_FILE = "__file__"
PARENT = "parent"
PARENTS = "parents"
DIRNAME = "dirname"

# The calls that give a path back as the same place.
SAME_PLACE = frozenset({"Path", "abspath", "absolute", "fspath", "realpath", "resolve", "str"})

# HELPERS ---------------------------------------------------------------- #


def stated_start(node: Optional[ast.AST], assigned: Dict[str, ast.AST], depth: int = 0) -> str:
    """Give the text that a path starts with, as far as the file states it, or an empty text: a text, one joined from more, a path built from one, or a name that stands for one."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else ""
    if node is None or depth > MAX_STEPS:
        return ""
    if isinstance(node, ast.JoinedStr):
        first = node.values[0] if node.values else None
        return stated_start(first.value if isinstance(first, ast.FormattedValue) else first, assigned, depth + 1)
    if isinstance(node, ast.Name):
        return stated_start(assigned.get(node.id), assigned, depth + 1)
    if isinstance(node, ast.BinOp):
        return stated_start(node.left, assigned, depth + 1)
    if isinstance(node, ast.Call) and last_name(node.func) in PATH_BUILDERS:
        of_a_path = isinstance(node.func, ast.Attribute) and stated_start(node.func.value, assigned, depth + 1)
        return of_a_path or stated_start(node.args[0] if node.args else None, assigned, depth + 1)
    return ""


def written_paths(call: ast.Call) -> List[ast.AST]:
    """List the expressions of the places that a call writes, moves, or removes, or none for any other call."""
    name, owner = last_name(call.func), call.func.value if isinstance(call.func, ast.Attribute) else None
    if name == OPEN_CALL:
        path, modes = ([owner], call.args[:1]) if owner is not None and last_name(owner) not in WRITE_MODULES else (call.args[:1], call.args[1:2])
        modes = modes + [keyword.value for keyword in call.keywords if keyword.arg == "mode"]
        return path if any(isinstance(mode, ast.Constant) and WRITING_MODE.search(str(mode.value)) for mode in modes) else []
    if name in WRITE_FUNCTIONS and (owner is None or last_name(owner) in WRITE_MODULES):
        return list(call.args)
    of_a_text = name == "replace" and len(call.args) != 1
    return [owner] if name in PATH_WRITES and owner is not None and not of_a_text else []


def call_problems(call: ast.Call, assigned: Dict[str, ast.AST]) -> List[str]:
    """Say what a call reaches: the home folder, or a fixed place that it writes. A path that the code is given is no such place, even with its home mark expanded."""
    name = last_name(call.func)
    if name == "home" and isinstance(call.func, ast.Attribute) and last_name(call.func.value) == "Path":
        return ["asks Path.home() for the home folder"]
    if name == EXPAND_CALL:
        starts = [stated_start(node, assigned) for node in [*call.args[:1], *([call.func.value] if isinstance(call.func, ast.Attribute) else [])]]
        return [f"expands {start} to the home folder" for start in starts if start.startswith(HOME_MARK)]
    starts = [stated_start(path, assigned) for path in written_paths(call)]
    return [f"writes to {start}, a fixed place outside the engine, by {name}" for start in starts if ABSOLUTE_PATTERN.match(start)]


def own_place(node: ast.AST, path: Path) -> Optional[Path]:
    """Give the place that an expression works out from the file's own path, or None."""
    if isinstance(node, ast.Name):
        return path if node.id == OWN_FILE else None
    if isinstance(node, ast.Call):
        inner = node.args[0] if node.args else node.func.value if isinstance(node.func, ast.Attribute) else None
        place = own_place(inner, path) if inner is not None and last_name(node.func) in (*SAME_PLACE, DIRNAME) else None
        return place.parent if place and last_name(node.func) == DIRNAME else place
    if isinstance(node, ast.Attribute) and node.attr == PARENT:
        place = own_place(node.value, path)
        return place.parent if place else None
    if isinstance(node, ast.Subscript) and last_name(node.value) == PARENTS and isinstance(node.value, ast.Attribute):
        place, number = own_place(node.value.value, path), node.slice
        is_there = place is not None and isinstance(number, ast.Constant) and isinstance(number.value, int) and 0 <= number.value < len(place.parents)
        return place.parents[number.value] if is_there else None
    return None


def is_root(node: ast.AST, path: Path, engine_root: Path) -> bool:
    """Tell whether an expression works out the engine's folder with nothing given to it: by the constant, by the session's variable, or from the file's own path."""
    if isinstance(node, (ast.Attribute, ast.Name)):
        return last_name(node) == ROOT_CONSTANT and isinstance(node.ctx, ast.Load) or own_place(node, path) == engine_root
    if isinstance(node, ast.Call) and last_name(node.func) == ROOT_FUNCTION:
        return len(node.args) + len(node.keywords) == 1
    key = node.slice if isinstance(node, ast.Subscript) else node.args[0] if isinstance(node, ast.Call) and last_name(node.func) in LOOKUP_CALLS and node.args else None
    named = key.value if isinstance(key, ast.Constant) else last_name(key)
    return named in ROOT_VARIABLES if isinstance(named, str) and named else own_place(node, path) == engine_root
