"""The reading of a project's folder: the units that a path from it reaches."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from baseline.file_names import PROJECT_PROFILE_FOLDER_NAME

from ..rules.python_code import last_name
from .code_units import CodeIndex, CodeUnit, FoundNodes
from .path_searches import LISTING_FUNCTIONS, PACKAGE_WRITES, PATH_ATTRIBUTES, PATH_FUNCTIONS, PATH_LIKE_NAME, PATH_METHODS, OriginReader, Origins, PathSearch, argument_parameters, bound_origins, origins_of, package_of

# CONSTANTS ---------------------------------------------------------------- #

# What asks the disk about a path.
READING_METHODS = frozenset({"exists", "getmtime", "getsize", "is_dir", "is_file", "is_symlink", "isdir", "isfile", "islink", "lexists", "lstat", "open", "read_bytes", "read_text", "readlink", "samefile", "stat"})
PROGRAMS_PACKAGE = "subprocess"
PROJECT = "project"
PROJECT_NAME = re.compile(r"project|(?:^|_)cwd(?:_|$)", re.IGNORECASE)
PROJECT_FOLDER_CONSTANT = re.compile(r"PROJECT\w*_FOLDER_NAME$")
CURRENT_FOLDER_CALLS = frozenset({"cwd", "getcwd"})
LOOKUP_CALLS = frozenset({"get", "getenv", "pop"})

# HELPERS ---------------------------------------------------------------- #


def names_project(node: ast.AST) -> bool:
    """Tell whether a node names a project or the current folder: by a name in small letters, or as a value looked up under such a name."""
    if isinstance(node, (ast.Attribute, ast.Name)):
        name = last_name(node)
        return not name.isupper() and PROJECT_NAME.search(name) is not None
    keys = node.args[:1] if isinstance(node, ast.Call) and last_name(node.func) in LOOKUP_CALLS else [node.slice] if isinstance(node, ast.Subscript) else []
    return any(PROJECT_NAME.search(key.value if isinstance(key, ast.Constant) and isinstance(key.value, str) else last_name(key)) is not None for key in keys)


def names_project_folder(node: ast.AST) -> bool:
    """Tell whether a node is the name of a folder that the engine keeps in a project."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str) and node.value.split("/")[0] == PROJECT_PROFILE_FOLDER_NAME
    return PROJECT_FOLDER_CONSTANT.search(last_name(node)) is not None


def is_current_folder(node: ast.AST) -> bool:
    """Tell whether a node asks for the current folder."""
    return isinstance(node, ast.Call) and last_name(node.func) in CURRENT_FOLDER_CALLS


def values_before_a_slash(text: ast.JoinedStr) -> List[ast.AST]:
    """List the values of a text that a slash follows, which begin a path."""
    return [value for value, after in zip(text.values, text.values[1:]) if isinstance(after, ast.Constant) and str(after.value).startswith("/")]


# CORE - PROJECTS ---------------------------------------------------------------- #


class ProjectSearch(PathSearch):
    """The search for the functions that build a path from a project's folder: the names that say so, and what is reached from them by a parameter, a result, or a field of an object."""

    def __init__(self, index: CodeIndex) -> None:
        super().__init__(index)
        self.taken: Dict[CodeUnit, Set[str]] = {unit: set() for unit in self.units}
        self.giving: Set[CodeUnit] = set()
        self.fields: Set[Tuple[str, str]] = set()

    def _reader_for(self, unit: CodeUnit) -> OriginReader:
        """Give the reader of what a project's folder is in a unit."""

        def reader(node: ast.AST, bound: Origins) -> Optional[FrozenSet[str]]:
            """Mark a node that names a project, a call that gives its folder, and a field that holds it."""
            if names_project(node) or is_current_folder(node):
                return frozenset({PROJECT})
            if isinstance(node, ast.Call) and any(other in self.giving for other in self.index.reached_by(unit, node.func)):
                return frozenset({PROJECT})
            if isinstance(node, ast.Attribute):
                if self.fields_read(unit, node) & self.fields:
                    return frozenset({PROJECT})
                if node.attr in PATH_ATTRIBUTES or PATH_LIKE_NAME.search(node.attr):
                    return origins_of(node.value, bound, reader)
            return None

        return reader

    def _bound_in(self, unit: CodeUnit, reader: OriginReader) -> Origins:
        """Give what each name of a unit comes from."""
        return bound_origins({name: frozenset({PROJECT}) for name in self.taken[unit]}, self.bindings[unit], reader)

    def _spread(self, unit: CodeUnit) -> bool:
        """Mark each parameter, result, and field that a unit gives a project's folder to, and tell whether any is new."""
        reader = self._reader_for(unit)
        bound = self._bound_in(unit, reader)
        before = (len(self.giving), len(self.fields), sum(map(len, self.taken.values())))
        for call in self.calls[unit]:
            for other in self.index.reached_by(unit, call.func):
                if other in self.taken:
                    self.taken[other].update(name for name, argument in argument_parameters(other, call) if origins_of(argument, bound, reader))
        self.fields.update(field for field, value in self.fields_given(unit) if origins_of(value, bound, reader))
        returned = [node.value for node in ast.walk(unit.node) if isinstance(node, (ast.Return, ast.Yield, ast.YieldFrom))]
        if any(origins_of(value, bound, reader) for value in returned):
            self.giving.add(unit)
        return before != (len(self.giving), len(self.fields), sum(map(len, self.taken.values())))

    def _path_nodes(self, unit: CodeUnit) -> List[ast.AST]:
        """List the nodes of a unit that build or ask for a path from a project's folder, list that folder with other values, name the engine's own folder in a project, or start a program, which can read the folder it runs in."""
        reader = self._reader_for(unit)
        bound = self._bound_in(unit, reader)
        found: List[ast.AST] = []
        for node in ast.walk(unit.node):
            parts: List[ast.AST] = []
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                parts = [node.left, node.right]
            elif isinstance(node, ast.Call):
                name = last_name(node.func)
                if is_current_folder(node) or name in PACKAGE_WRITES[PROGRAMS_PACKAGE] and package_of(node) == PROGRAMS_PACKAGE:
                    found.append(node)
                elif name in PATH_METHODS | READING_METHODS and isinstance(node.func, ast.Attribute):
                    parts = [node.func.value, *node.args]
                elif name in (PATH_FUNCTIONS - {"str"}) | LISTING_FUNCTIONS | READING_METHODS:
                    parts = list(node.args)
            elif isinstance(node, (ast.List, ast.Set)) and not isinstance(getattr(node, "ctx", None), ast.Store):
                parts = list(node.elts)
            elif isinstance(node, ast.JoinedStr):
                parts = values_before_a_slash(node)
            if any(origins_of(part, bound, reader) or names_project_folder(part) for part in parts):
                found.append(node)
        return found

    def found(self) -> FoundNodes:
        """Give the units that build a path from a project's folder, each with the nodes that do so."""
        while any([self._spread(unit) for unit in self.units]):
            pass
        return {unit: nodes for unit in self.units for nodes in [self._path_nodes(unit)] if nodes}


def project_reading_units(index: CodeIndex) -> FoundNodes:
    """Give the units that build a path from a project's folder or from the current folder, each with the nodes that do so."""
    return ProjectSearch(index).found()
