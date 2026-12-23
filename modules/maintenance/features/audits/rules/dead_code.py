"""The audit `dead_code`: each function or method that no other code reaches, or that only tests reach, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import ast
import importlib
import importlib.util
import re
import subprocess
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import TESTS_FOLDER, read_lines, relative_name
from .python_code import FUNCTION_NODES, PYTHON_SUFFIX, UNTITLED_METHOD_PATTERN, WORD_PATTERN, is_library_module, last_name, nodes_of, parse_text
from .python_scopes import file_bindings, imported_names, local_names

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Definition:
    """One function that a file defines: its name, its first and last line, whether it is a method, and whether the library calls it."""

    name: str
    line: int
    last_line: int
    is_method: bool = False
    is_called_by_library: bool = False


@dataclass
class FileUses:
    """What one file defines and names. `names` holds each name that is no local, with its line. `imported` holds each name taken from a file, by the last part of that file's module name, and `of_files` each attribute of a name that stands for a whole file, with that file's name. `attributes` holds every attribute, and `stated` each name by which the file looks a function up as a text."""

    definitions: List[Definition] = field(default_factory=list)
    names: List[Tuple[str, int]] = field(default_factory=list)
    imported: Set[Tuple[str, str]] = field(default_factory=set)
    of_files: Set[Tuple[str, str]] = field(default_factory=set)
    attributes: List[Tuple[str, int]] = field(default_factory=list)
    stated: Set[str] = field(default_factory=set)

    @cached_property
    def members(self) -> FrozenSet[str]:
        """Give the names of the attributes."""
        return frozenset(name for name, _line in self.attributes)

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "dead_code"
SHELL_FUNCTION_PATTERN = re.compile(r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(\)")

# A name that a runner or the language calls, so that no line of the code names it.

# How code looks a function up by a text, and how a constant that holds such a text is named.
LOOKUP_CALLS = ("getattr", "hasattr", "attrgetter", "methodcaller")
FUNCTION_CONSTANT = "FUNCTION"

# The types whose own members a common name such as `replace` can be, whatever object it is asked of.
COMMON_TYPES = (str, bytes, list, dict, set, tuple, int, float, Path, re.Pattern, re.Match, argparse.ArgumentParser, argparse.Namespace, subprocess.Popen, subprocess.CompletedProcess)

# HELPERS ---------------------------------------------------------------- #


def library_class(base: ast.expr, imports: Dict[str, str]) -> Optional[type]:
    """Give the class of the standard library that a class names as its base, or None for any other base."""
    parts: List[str] = []
    while isinstance(base, ast.Attribute):
        parts.insert(0, base.attr)
        base = base.value
    if not isinstance(base, ast.Name) or base.id not in imports:
        return None
    parts = imports[base.id].split(".") + parts
    if not is_library_module(parts[0]):
        return None
    try:
        found = getattr(importlib.import_module(".".join(parts[:-1])), parts[-1])
    except (ImportError, AttributeError, ValueError):
        return None
    return found if isinstance(found, type) else None


def library_method_lines(tree: ast.Module) -> Set[int]:
    """Give the lines of the methods that the standard library calls: each that overrides a member of a base class, and each `visit_` method of a syntax tree visitor."""
    imports = imported_names(tree)
    found: Set[int] = set()
    for node in nodes_of(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        bases = [base for base in (library_class(base, imports) for base in node.bases) if base]
        visits = any(issubclass(base, ast.NodeVisitor) for base in bases)
        found.update(
            method.lineno
            for method in node.body
            if isinstance(method, FUNCTION_NODES) and (any(hasattr(base, method.name) for base in bases) or (visits and method.name.startswith("visit_")))
        )
    return found


def python_definitions(tree: ast.Module) -> List[Definition]:
    """List each function and method that a Python file defines."""
    called = library_method_lines(tree)
    methods = {id(method) for node in nodes_of(tree) if isinstance(node, ast.ClassDef) for method in node.body}
    return [Definition(node.name, node.lineno, node.end_lineno or node.lineno, id(node) in methods, node.lineno in called) for node in nodes_of(tree) if isinstance(node, FUNCTION_NODES)]


def stated_names(tree: ast.Module) -> Set[str]:
    """Give each word in the texts by which a file looks functions up: those it asks an object for, those of its constants when it asks by a text at all, and those of a constant named for a function."""
    lookups = [node for node in nodes_of(tree) if isinstance(node, ast.Call) and last_name(node.func) in LOOKUP_CALLS]
    constants = [node for node in tree.body if isinstance(node, ast.Assign) and (lookups or any(FUNCTION_CONSTANT in last_name(target) for target in node.targets))]
    texts = [node.value for holder in (*lookups, *constants) for node in ast.walk(holder) if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    return {text for text in texts if WORD_PATTERN.fullmatch(text)}


def local_uses(tree: ast.Module) -> Set[int]:
    """Give the ids of the names inside a function that stand for its own arguments and locals, and so for no function of the file."""
    found: Set[int] = set()
    for function in nodes_of(tree):
        if isinstance(function, FUNCTION_NODES):
            own = local_names(function)
            found.update(id(node) for node in nodes_of(function) if isinstance(node, ast.Name) and node.id in own)
    return found


@lru_cache(maxsize=None)
def python_uses(text: str) -> FileUses:
    """Read what a Python text defines and names, once for each text, or nothing from one that cannot be parsed."""
    try:
        tree = parse_text(text)
    except (SyntaxError, ValueError):
        return FileUses()
    uses, bindings = FileUses(python_definitions(tree), stated=stated_names(tree)), file_bindings(tree)
    locals_used = local_uses(tree)
    for node in nodes_of(tree):
        if isinstance(node, ast.ImportFrom):
            uses.imported.update(((node.module or "").split(".")[-1], alias.name) for alias in node.names)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and id(node) not in locals_used:
            uses.names.append((node.id, node.lineno))
        elif isinstance(node, ast.Attribute):
            owner = last_name(node.value)
            if owner in bindings:
                uses.of_files.add((bindings[owner], node.attr))
            uses.attributes.append((node.attr, node.lineno))
    return uses


def shell_uses(text: str) -> FileUses:
    """Read what a shell script defines and names. A function of a script is reached from any script that names it."""
    uses = FileUses()
    for number, line in enumerate(text.splitlines(), start=1):
        match = SHELL_FUNCTION_PATTERN.match(line)
        if match:
            uses.definitions.append(Definition(match.group(1), number, number))
        words = [(word, number) for word in WORD_PATTERN.findall(line[match.end() :] if match else line)]
        uses.names.extend(words)
        uses.attributes.extend(words)
    return uses


def is_test(path: Path) -> bool:
    """Tell whether a file belongs to the tests of a part."""
    return TESTS_FOLDER in path.parts

# CORE - REACH ---------------------------------------------------------------- #


def reaches_itself(uses: FileUses, definition: Definition) -> bool:
    """Tell whether a file names a function that it defines, outside the function's own lines."""
    named = uses.attributes if definition.is_method else uses.names
    return definition.name in uses.stated or any(name == definition.name and not definition.line <= line <= definition.last_line for name, line in named)


def reaches(uses: FileUses, path: Path, definition: Definition, is_a_member: bool) -> bool:
    """Tell whether a file reaches a function of another file: by an import from it, as an attribute of that file, by a text, or as an attribute of an object that can be no other thing, since no class has a member of that name."""
    name = definition.name
    if name in uses.stated or (path.stem, name) in uses.imported or (path.stem, name) in uses.of_files:
        return True
    return (definition.is_method or not is_a_member) and name in uses.members

# CORE - DEAD CODE ---------------------------------------------------------------- #


def dead_code_findings(files: Sequence[Path], uses: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each function in the files that no code of the files and the uses (more code files) reaches, and each outside the tests that only tests reach, with each path relative to the folder."""
    every = {path: (python_uses if path.suffix == PYTHON_SUFFIX else shell_uses)("\n".join(read_lines(path)) + "\n") for path in dict.fromkeys(map(Path, [*files, *uses]))}
    members = {definition.name for found in every.values() for definition in found.definitions if definition.is_method}
    findings: List[Finding] = []
    for path in map(Path, files):
        for definition in every[path].definitions:
            name = definition.name
            if definition.is_called_by_library or UNTITLED_METHOD_PATTERN.match(name) or reaches_itself(every[path], definition):
                continue
            is_a_member = name in members or any(hasattr(common, name) for common in COMMON_TYPES)
            users = [other for other, found in every.items() if other != path and reaches(found, path, definition, is_a_member)]
            if not users:
                findings.append(Finding(AUDIT_NAME, relative_name(folder, path), definition.line, f"no other line names the function {name}"))
            elif all(map(is_test, users)) and not is_test(path):
                findings.append(Finding(AUDIT_NAME, relative_name(folder, path), definition.line, f"only tests name the function {name}"))
    return findings
