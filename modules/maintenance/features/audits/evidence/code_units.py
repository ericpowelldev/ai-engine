"""Python code as the units that a reader judges: each function whole, with the line of its class and the constants it reads, and each statement outside a function. An index of files finds the units that a call reaches."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import collections
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from ..rules.files import TESTS_FOLDER, read_lines
from .pieces import Place, ended, text_hash
from ..rules.python_code import FUNCTION_NODES, OWN_OBJECTS, ImportedName, imported_files, last_name, parse_python

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True, eq=False)
class CodeUnit:
    """A function with its decorators, or a statement outside a function: the file that holds it, its name with the names of its classes before it (empty for a statement), its lines, and the class that holds it. A function inside a function is a part of the outer one."""

    file: "CodeFile"
    name: str
    node: ast.AST
    first_line: int
    last_line: int
    holder: Optional[ast.ClassDef] = None

    @property
    def is_function(self) -> bool:
        """Whether the unit is a function."""
        return isinstance(self.node, FUNCTION_NODES)

    @property
    def short_name(self) -> str:
        """The function's own name, without the names of its classes."""
        return self.name.rpartition(".")[2]

    @property
    def parameters(self) -> List[str]:
        """The names of the function's parameters in their order, without the object that a method is called on."""
        if not self.is_function:
            return []
        stated = self.node.args
        names = [argument.arg for argument in (*stated.posonlyargs, *stated.args, *stated.kwonlyargs)]
        return names[1:] if self.holder is not None and names[:1] in (["self"], ["cls"]) else names

    @property
    def place(self) -> Place:
        """The unit as a reader sees it: the constants that it reads, the line of its class with the fields that it reads, and its own lines."""
        return Place(self.file.label, self.first_line, self.last_line, self.file.unit_text(self))

    @property
    def hash(self) -> str:
        """The hash of what a reader sees of the unit."""
        return text_hash(self.name, self.place.text)


# The units that a search finds, in the order of the code, each with the nodes by which it was found.
FoundNodes = Dict[CodeUnit, List[ast.AST]]

# CONSTANTS ---------------------------------------------------------------- #

IMPORT_NODES = (ast.Import, ast.ImportFrom)
ASSIGN_NODES = (ast.AnnAssign, ast.Assign, ast.AugAssign)
GAP_MARK = "..."

# The methods of Python's own values. A call of one says nothing about the class it is called on.
VALUE_TYPES = (bytes, collections.Counter, collections.OrderedDict, collections.deque, dict, frozenset, io.StringIO, list, Path, set, str)
VALUE_METHODS = frozenset(name for kind in VALUE_TYPES for name in dir(kind))

# HELPERS ---------------------------------------------------------------- #


def first_line_of(node: ast.AST) -> int:
    """Give the first line of a statement, its decorators included."""
    return min([node.lineno, *(decorator.lineno for decorator in getattr(node, "decorator_list", ()))])


def assigned_names(node: ast.AST) -> List[str]:
    """List the plain names that an assignment binds."""
    if not isinstance(node, ASSIGN_NODES):
        return []
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return [part.id for target in targets for part in ast.walk(target) if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store)]


def assigned_lines(body: Sequence[ast.stmt]) -> Dict[str, Set[int]]:
    """Give the lines of the assignments of each name that a body binds."""
    found: Dict[str, Set[int]] = {}
    for node in body:
        for name in assigned_names(node):
            found.setdefault(name, set()).update(range(node.lineno, node.end_lineno + 1))
    return found


def is_docstring(node: ast.AST) -> bool:
    """Tell whether a statement is a text alone, as a docstring is."""
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)

# CORE - FILES ---------------------------------------------------------------- #


class CodeFile:
    """A Python file: its path, the path that a reader sees, its lines, and its units in the order of the code."""

    def __init__(self, path: Path, label: str) -> None:
        self.path = path
        self.label = label
        self.tree = parse_python(path)
        self.lines = read_lines(path)
        self.assigned = assigned_lines(self.tree.body)
        self.units = list(self._units_in(self.tree.body, "", None))

    @property
    def docstring(self) -> str:
        """The opening description of the file, or an empty text."""
        return ast.get_docstring(self.tree) or ""

    @property
    def functions(self) -> List[CodeUnit]:
        """The functions of the file, those of its classes included."""
        return [unit for unit in self.units if unit.is_function]

    @property
    def is_test(self) -> bool:
        """Whether the file sits in a tests folder of what is audited."""
        return TESTS_FOLDER in Path(self.label).parts

    def _units_in(self, body: Sequence[ast.stmt], prefix: str, holder: Optional[ast.ClassDef]) -> Iterator[CodeUnit]:
        """Give the units of a body, those of its classes included, without its imports and its docstring."""
        for node in body:
            if isinstance(node, ast.ClassDef):
                yield from self._units_in(node.body, f"{prefix}{node.name}.", node)
            elif not isinstance(node, IMPORT_NODES) and not is_docstring(node):
                name = f"{prefix}{node.name}" if isinstance(node, FUNCTION_NODES) else ""
                yield CodeUnit(self, name, node, first_line_of(node), node.end_lineno, holder)

    def text_of_lines(self, numbers: Iterable[int]) -> str:
        """Give some lines of the file, by their numbers, in the order of the file."""
        return "".join(ended(self.lines[number - 1]) for number in sorted(set(numbers)) if number <= len(self.lines))

    def text_with_gaps(self, numbers: Iterable[int]) -> str:
        """Give some lines of the file in its order, with a mark in place of the code left out between two of them."""
        chosen = sorted(set(numbers))
        parts = [self.text_of_lines(chosen[:1])]
        for before, number in zip(chosen, chosen[1:]):
            left_out = next((line for line in self.lines[before : number - 1] if line.strip()), "")
            if left_out:
                parts.append(f"{left_out[: len(left_out) - len(left_out.lstrip())]}{GAP_MARK}\n")
            parts.append(ended(self.lines[number - 1]))
        return "".join(parts)

    def unit_text(self, unit: CodeUnit, shown: Optional[Set[int]] = None) -> str:
        """Give the text of a unit, or of the lines of it that are shown, after the constants of the file that it reads there, and after the line of its class with the class's fields that it reads there."""
        whole = set(range(unit.first_line, unit.last_line + 1))
        own = whole if shown is None else shown
        nodes = [node for node in ast.walk(unit.node) if getattr(node, "lineno", 0) in own]
        names = {node.id for node in nodes if isinstance(node, ast.Name)}
        constants = {line for name in names for line in self.assigned.get(name, ())} - whole
        parts = [self.text_of_lines(constants)] if constants else []
        if unit.holder is not None:
            fields = assigned_lines(unit.holder.body)
            read = {node.attr for node in nodes if isinstance(node, ast.Attribute) and last_name(node.value) in (*OWN_OBJECTS, unit.holder.name)}
            heading = set(range(first_line_of(unit.holder), max(unit.holder.lineno, first_line_of(unit.holder.body[0]) - 1) + 1))
            parts.append(self.text_of_lines((heading | {line for name in read | names for line in fields.get(name, ())}) - whole))
        return "\n".join([*parts, self.text_with_gaps(own)])

# CORE - INDEX ---------------------------------------------------------------- #


class CodeIndex:
    """Python files with the units that their calls reach: by an import, in the same file, in the same class, or, for a method of an object that the file does not say, by the method's name in any class."""

    def __init__(self, files: Mapping[Path, str], roots: Sequence[Path]) -> None:
        self.files: Dict[Path, CodeFile] = {Path(path).resolve(): CodeFile(Path(path).resolve(), label) for path, label in files.items()}
        self.roots = [Path(root) for root in roots]
        self._functions = {path: {unit.name: unit for unit in file.functions} for path, file in self.files.items()}
        self._brought = {path: self._brought_names(file) for path, file in self.files.items()}
        self._methods: Dict[str, List[CodeUnit]] = {}
        for file in self.files.values():
            for unit in file.functions:
                if unit.holder is not None and not file.is_test:
                    self._methods.setdefault(unit.short_name, []).append(unit)

    @property
    def units(self) -> List[CodeUnit]:
        """Every unit of the files outside the tests, in the order of the files."""
        return [unit for file in self.files.values() if not file.is_test for unit in file.units]

    @property
    def imported(self) -> Dict[Path, Set[Path]]:
        """The files of the index that each file imports from."""
        return {path: {origin for origin, _name in brought.values() if origin in self.files and origin != path} for path, brought in self._brought.items()}

    def _brought_names(self, file: CodeFile) -> Dict[str, Tuple[Path, str]]:
        """Give, for each name that an import of a file binds, the file it comes from and the name there, which is empty for a whole file."""
        found: Dict[str, Tuple[Path, str]] = {}
        for node in ast.walk(file.tree):
            for alias in node.names if isinstance(node, IMPORT_NODES) else ():
                if isinstance(node, ast.Import):
                    name = ImportedName(node.lineno, tuple(alias.name.split(".")))
                else:
                    name = ImportedName(node.lineno, tuple(node.module.split(".")) if node.module else (), node.level, (alias.name,))
                reached = imported_files(name, file.path, self.roots)
                if alias.name in reached:
                    found[alias.asname or alias.name] = (reached[alias.name].resolve(), "")
                elif "" in reached:
                    found[alias.asname or alias.name] = (reached[""].resolve(), alias.name if isinstance(node, ast.ImportFrom) else "")
        return found

    def _named(self, path: Path, name: str) -> List[CodeUnit]:
        """Give the function of a name in a file, or the first method of the class of that name."""
        functions = self._functions.get(path, {})
        unit = functions.get(name) or functions.get(f"{name}.__init__")
        return [unit] if unit is not None else []

    def statements_of(self, unit: CodeUnit, name: str, holder: Optional[ast.AST] = None) -> List[CodeUnit]:
        """List the statements that assign a name which a unit reads: of its own file or the file that the name is brought from, or, for an attribute, of the brought file that its holder names."""
        brought = self._brought[unit.file.path]
        if holder is None:
            path, there = brought.get(name) or (unit.file.path, name)
        else:
            path, there = brought.get(holder.id, (None, "")) if isinstance(holder, ast.Name) else (None, "")
            path, there = (None, "") if there else (path, name)
        file = self.files.get(path)
        return [other for other in file.units if not other.is_function and there in assigned_names(other.node)] if file else []

    def reached_by(self, unit: CodeUnit, called: ast.AST) -> List[CodeUnit]:
        """List the units that a called name or attribute of a unit stands for, or none where no file of the index holds it."""
        if isinstance(called, ast.Name):
            origin = self._brought[unit.file.path].get(called.id)
            return self._named(*(origin if origin and origin[1] else (unit.file.path, called.id)))
        if not isinstance(called, ast.Attribute):
            return []
        if isinstance(called.value, ast.Name):
            brought = self._brought[unit.file.path].get(called.value.id)
            if brought and not brought[1]:
                return self._named(brought[0], called.attr)
            if called.value.id in OWN_OBJECTS and unit.holder is not None:
                own = [other for other in unit.file.functions if other.holder is unit.holder and other.short_name == called.attr]
                if own:
                    return own
        return [] if called.attr in VALUE_METHODS else list(self._methods.get(called.attr, ()))
