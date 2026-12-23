"""What a question has its reader open beyond the piece, as a hash that goes into the key of the verdict: for each value of an item's `opens`, the function that gives what a piece leads there."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import json
import re
from functools import cached_property
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULE_FILE_NAME, PROFILE_LIMITS_KEY
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE, part_name

from ..collectors import FORMS_FOLDER, Evidence
from ..declared import CONTENT_FOLDER, OPTIONS_FIELD, declared_object, stock_limits_of
from ..rules.files import DOCS_FOLDER, FIXTURES_FOLDER, MAINTENANCE_FILE, TESTS_FOLDER, list_text_files
from ..rules.python_code import PYTHON_SUFFIX, ImportedName, imported_files
from .code_units import CodeFile, CodeUnit
from .path_searches import calls_in
from .pieces import Piece, Place, text_hash
from .write_searches import writing_units

# CONSTANTS ---------------------------------------------------------------- #

AMENDMENTS_FOLDER = "amendments"
INSTRUCTIONS_FOLDER = "instructions"
SKILLS_FOLDER = "skills"
GLOSSARY_FOLDER = "glossary"
PRINCIPLES_DOCUMENT = Path(DOCS_FOLDER, "principles.md")
GLOSSARY_DOCUMENT = Path(DOCS_FOLDER, "glossary.md")
FILES_HEAD = "Files:"
SETUP_NAMES = ("asyncSetUp", "setUp", "setUpClass", "setUpModule")
# The calls of a test that are followed: into its helpers, and from them into what they set up.
CALL_DEPTH = 2

RESEMBLES = re.compile(r"\[resembles (\S+) of ([^\]]+)\]")
NAMED_SKILL = re.compile(r"\{\{SKILL:([^}]+)\}\}")
NAMED_DOCUMENT = re.compile(r"(?:\]\(|`|\{\{(?:FILE|INCLUDE):)([\w./-]+\.md)")

# HELPERS ---------------------------------------------------------------- #


def _file_state(path: Path) -> str:
    """Give the path and the hash of a file."""
    return f"{path}:{text_hash(path.read_text(encoding='utf-8', errors='surrogateescape'))}"


def _unit_state(unit: CodeUnit) -> str:
    """Give the file, the name, and the hash of a unit."""
    return f"{unit.file.label}:{unit.name}:{unit.hash}"


def _is_caught(unit: CodeUnit, call: ast.Call) -> bool:
    """Tell whether a call of a unit stands in the body of a `try` that has a handler."""
    tries = (node for node in ast.walk(unit.node) if isinstance(node, ast.Try) and node.handlers)
    return any(found is call for node in tries for statement in node.body for found in ast.walk(statement))


def _content_names(relative: Path) -> Set[str]:
    """Give the names by which an amendment may mean a document, from its path under `content/`."""
    kind, *parts = relative.with_suffix("").parts
    if not parts:
        return set()
    names = {INSTRUCTIONS_FOLDER} if kind == INSTRUCTIONS_FOLDER else set()
    if parts[-1] + MARKDOWN_SUFFIX != README_FILE:
        return names | {parts[-1] if len(parts) == 1 else part_name(parts[0], parts[-1])}
    own = [part for part in parts[:-1] if part != SKILLS_FOLDER]
    return names | ({"-".join(own)} if own else set())


# CORE - OPENINGS ---------------------------------------------------------------- #


class Openings:
    """What the questions of a run open, worked out once from the evidence. Each value of `opens` gives, for a piece, the states of what the reader would open."""

    def __init__(self, evidence: Evidence) -> None:
        self.evidence = evidence
        self.values: Mapping[str, Callable[[Piece], Iterable[str]]] = {
            "amended": self.amended,
            "called": self.called,
            "callers": self.callers,
            "catchers": self.catchers,
            "engine_glossary": self.engine_glossary,
            "engine_principles": self.engine_principles,
            "forms": self.forms,
            "item_tests": self.item_tests,
            "maintained": self.maintained,
            "module_glossaries": self.module_glossaries,
            "module_texts": self.module_texts,
            "named": self.named,
            "naming_tests": self.naming_tests,
            "options": self.options,
            "resembled": self.resembled,
            "shown_files": self.shown_files,
        }

    def hash_of(self, piece: Piece, opens: Sequence[str]) -> str:
        """Give the hash of all that the values lead to from a piece."""
        return text_hash(*(state for value in sorted(opens) for state in (value, *sorted(set(self.values[value](piece))))))

    # The Code //

    @cached_property
    def _units(self) -> Dict[Tuple[str, int], CodeUnit]:
        """The functions of the code, tests included, by the label of their file and their first line."""
        return {(file.label, unit.first_line): unit for file in self.evidence.index.files.values() for unit in file.functions}

    @cached_property
    def _by_name(self) -> Dict[str, List[CodeUnit]]:
        """The functions outside a class and outside the tests, by their names."""
        found: Dict[str, List[CodeUnit]] = {}
        for unit in self.evidence.index.units:
            if unit.is_function and unit.holder is None:
                found.setdefault(unit.name, []).append(unit)
        return found

    @cached_property
    def _imports(self) -> Dict[Path, Set[str]]:
        """The names that the plain imports of each file bind."""
        return {path: {(alias.asname or alias.name).split(".")[0] for node in ast.walk(file.tree) if isinstance(node, ast.Import) for alias in node.names} for path, file in self.evidence.index.files.items()}

    def _reached(self, unit: CodeUnit, called: ast.AST) -> List[CodeUnit]:
        """List the functions that a call reaches, also by the name alone on a module that no import statement names."""
        found = self.evidence.index.reached_by(unit, called)
        if found or not isinstance(called, ast.Attribute) or not isinstance(called.value, ast.Name) or called.value.id in self._imports[unit.file.path]:
            return found
        return self._by_name.get(called.attr, [])

    @cached_property
    def _calls(self) -> Dict[CodeUnit, List[Tuple[CodeUnit, ast.Call]]]:
        """Each function with the units outside the tests that call it, and the call."""
        found: Dict[CodeUnit, List[Tuple[CodeUnit, ast.Call]]] = {}
        for unit in self.evidence.index.units:
            for call in calls_in(unit):
                for other in self._reached(unit, call.func):
                    found.setdefault(other, []).append((unit, call))
        return found

    def _own_units(self, piece: Piece) -> List[CodeUnit]:
        """Give the functions that the places of a piece show."""
        return [self._units[key] for place in piece.places for key in [(place.path, place.first_line)] if key in self._units]

    def _file_of(self, place: Place) -> Optional[CodeFile]:
        """Give the file of code that a place shows, or None."""
        return self._labelled.get(place.path)

    @cached_property
    def _labelled(self) -> Dict[str, CodeFile]:
        """The files of code by their labels."""
        return {file.label: file for file in self.evidence.index.files.values()}

    def callers(self, piece: Piece) -> Iterator[str]:
        """Each function that calls one of the piece."""
        for unit in self._own_units(piece):
            yield from (_unit_state(caller) for caller, _call in self._calls.get(unit, ()))

    def catchers(self, piece: Piece) -> Iterator[str]:
        """The callers of a function of the piece, and above each that does not catch around its call, its callers."""
        waiting, seen = self._own_units(piece), set()
        while waiting:
            for caller, call in self._calls.get(waiting.pop(), ()):
                yield _unit_state(caller)
                if caller not in seen and not _is_caught(caller, call):
                    seen.add(caller)
                    waiting.append(caller)

    def called(self, piece: Piece) -> Iterator[str]:
        """What the functions of the piece call, the setup of their files and classes, and the helpers that their files import from a tests folder."""
        units = self._own_units(piece)
        files = {unit.file for unit in units}
        for file in files:
            for path in self._helpers(file):
                yield _file_state(path)
        setups = [other for file in files for other in file.functions if other.short_name in SETUP_NAMES]
        reached = [*units, *setups]
        for _step in range(CALL_DEPTH):
            reached = [other for unit in reached for call in calls_in(unit) for other in self._reached(unit, call.func)]
            yield from map(_unit_state, reached)
        yield from map(_unit_state, setups)

    def _helpers(self, file: CodeFile) -> Set[Path]:
        """Give the files under a tests folder that a file imports from."""
        found: Set[Path] = set()
        for node in ast.walk(file.tree):
            if isinstance(node, ast.ImportFrom):
                name = ImportedName(node.lineno, tuple(node.module.split(".")) if node.module else (), node.level, tuple(alias.name for alias in node.names))
                found.update(path.resolve() for path in imported_files(name, file.path, self.evidence.index.roots).values() if TESTS_FOLDER in path.parts)
        return found - {file.path}

    def shown_files(self, piece: Piece) -> Iterator[str]:
        """Each file of code that the piece shows a place of, whole."""
        for place in piece.places:
            file = self._file_of(place)
            if file is not None:
                yield _file_state(file.path)

    def resembled(self, piece: Piece) -> Iterator[str]:
        """Each function that the piece says one of its own resembles."""
        for name, label in RESEMBLES.findall(piece.text):
            file = self._labelled.get(label) or next((other for other in self.evidence.wide_index.files.values() if other.label == label), None)
            yield from (_unit_state(unit) for unit in (file.functions if file else ()) if unit.name == name)

    # The Files //

    def _paths(self, piece: Piece) -> Iterator[Path]:
        """Give the file or folder of each place of the piece that is on the disk."""
        for place in piece.places:
            for root in self.evidence.roots:
                path = Path(root, place.path)
                if path.exists():
                    yield path.resolve()
                    break

    @cached_property
    def _modules(self) -> List[Path]:
        """The folders of the target, the baseline, and each known module."""
        return list(dict.fromkeys(folder.resolve() for folder in (self.evidence.target.folder, self.evidence.engine_root / BASELINE_FOLDER_NAME, *self.evidence.modules)))

    @cached_property
    def _content(self) -> Dict[str, List[Path]]:
        """The documents of the content of every module, by each name that an amendment may give them."""
        found: Dict[str, List[Path]] = {}
        for module in self._modules:
            content = module / CONTENT_FOLDER
            for path in list_text_files(content, (MARKDOWN_SUFFIX,)) if content.is_dir() else []:
                relative = path.resolve().relative_to(content)
                if relative.parts[0] != AMENDMENTS_FOLDER:
                    for name in _content_names(relative):
                        found.setdefault(name, []).append(path.resolve())
        return found

    def amended(self, piece: Piece) -> Iterator[str]:
        """The documents that an amendment of the piece changes, by its name."""
        for path in self._paths(piece):
            parts = path.parts
            if path.suffix == MARKDOWN_SUFFIX and AMENDMENTS_FOLDER in parts[:-1]:
                name = path.stem if path.parent.name == AMENDMENTS_FOLDER else part_name(path.parent.name, path.stem)
                yield from map(_file_state, self._content.get(name, ()))

    def named(self, piece: Piece) -> Iterator[str]:
        """The skills and the documents that the piece names."""
        for name in NAMED_SKILL.findall(piece.text):
            yield from map(_file_state, self._content.get(name, ()))
        folders = [path.parent for path in self._paths(piece)]
        for stated in NAMED_DOCUMENT.findall(piece.text):
            found = next((folder / stated for folder in (*folders, *self._modules, self.evidence.engine_root) if (folder / stated).is_file()), None)
            if found is not None:
                yield _file_state(found.resolve())

    def item_tests(self, piece: Piece) -> Iterator[str]:
        """The tests and the fixtures that a list of files in the piece names."""
        for place in piece.places:
            head, *labels = place.text.splitlines() or [""]
            for label in labels if head == FILES_HEAD else ():
                if {TESTS_FOLDER, FIXTURES_FOLDER} & set(Path(label).parts):
                    yield from (_file_state(Path(root, label)) for root in self.evidence.roots[:1] if Path(root, label).is_file())

    def module_texts(self, piece: Piece) -> Iterator[str]:
        """Every document of the content of the module that holds the piece."""
        for path in self._paths(piece):
            holder = next((parent.parent for parent in path.parents if parent.name == CONTENT_FOLDER), self.evidence.target.folder)
            yield from map(_file_state, list_text_files(holder / CONTENT_FOLDER, (MARKDOWN_SUFFIX,)) if (holder / CONTENT_FOLDER).is_dir() else [])

    def module_glossaries(self, _piece: Piece) -> Iterator[str]:
        """The glossary of every module."""
        for module in self._modules:
            folder = module / CONTENT_FOLDER / GLOSSARY_FOLDER
            yield from map(_file_state, list_text_files(folder, (MARKDOWN_SUFFIX,)) if folder.is_dir() else [])

    def maintained(self, piece: Piece) -> Iterator[str]:
        """For each maintenance document of the piece, what its module writes and which forms of the library its code uses."""
        for folder in [path.parent for path in self._paths(piece) if path.name == MAINTENANCE_FILE]:
            forms = f"{LIB_FOLDER_NAME}.{FORMS_FOLDER.name}"
            for path in list_text_files(folder, (PYTHON_SUFFIX,), with_tests=False):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8", errors="surrogateescape"))):
                    if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(forms):
                        yield from (f"{node.module}.{alias.name}" for alias in node.names)
            yield from (_unit_state(unit) for unit in self._writers if folder in unit.file.path.parents)

    @cached_property
    def _writers(self) -> List[CodeUnit]:
        """The units that write, move, or remove a file."""
        return list(writing_units(self.evidence.index))

    def naming_tests(self, piece: Piece) -> Iterator[str]:
        """The tests of a module that name the option or the feature that the piece declares."""
        declaration = piece.places[0]
        name = declaration.text.partition(":")[0].rpartition(".")[2]
        for path in self._paths(piece):
            if path.name == MODULE_FILE_NAME:
                tests = path.parent / TESTS_FOLDER
                for file in list_text_files(tests, (PYTHON_SUFFIX,)) if tests.is_dir() else []:
                    if name in file.read_text(encoding="utf-8", errors="surrogateescape"):
                        yield _file_state(file)

    def options(self, _piece: Piece) -> Iterator[str]:
        """The options of every module, and the limits of the engine's own profile."""
        for module in self._modules:
            yield f"{module}:{json.dumps(declared_object(module).get(OPTIONS_FIELD), sort_keys=True)}"
        try:
            limits = stock_limits_of(self.evidence.engine_root)
        except (OSError, ValueError) as error:
            limits = str(error)
        yield f"{PROFILE_LIMITS_KEY}:{json.dumps(limits, sort_keys=True)}"

    # The Engine's Documents //

    def _engine_file(self, relative: Path) -> Iterator[str]:
        """The state of one file of the engine, or nothing when it is not there."""
        path = self.evidence.engine_root / relative
        if path.is_file():
            yield _file_state(path)

    def engine_principles(self, _piece: Piece) -> Iterator[str]:
        """The engine's principles."""
        return self._engine_file(PRINCIPLES_DOCUMENT)

    def engine_glossary(self, _piece: Piece) -> Iterator[str]:
        """The engine's glossary."""
        return self._engine_file(GLOSSARY_DOCUMENT)

    def forms(self, _piece: Piece) -> Iterator[str]:
        """The handed forms of the library."""
        folder = self.evidence.engine_root / FORMS_FOLDER
        yield from map(_file_state, list_text_files(folder, (PYTHON_SUFFIX, MARKDOWN_SUFFIX), with_tests=False) if folder.is_dir() else [])
