"""The audit `named_parts`: a part of a file that a document names and the file lacks, such as a constant, a function, or a section, and a document of a `docs/` folder that no other document points to. A path that names no file is left to `named_paths`, and a placeholder to `references`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, FrozenSet, List, NamedTuple, Optional, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULE_FILE_NAME
from lib.documents.headings import headings
from lib.documents.item import README_FILE

from .document_text import lines_outside_fences
from .findings import Finding, excerpt
from .files import DOCS_FOLDER, list_text_files, module_of, read_lines, relative_name
from .python_code import FUNCTION_NODES, PYTHON_SUFFIX, nodes_of, parse_python

# TYPES ---------------------------------------------------------------- #


class NamedPart(NamedTuple):
    """One part that a line names: its line number, where it starts in the line, its name, the file it is said to be in (empty for the document itself), and whether that file is said to be the engine's."""

    line: int
    start: int
    name: str
    file: str
    of_engine: bool

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "named_parts"

# The parts of the engine beside its modules, each of which keeps its own documents.
ENGINE_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME)
SEARCHED_SUFFIXES = (".md", ".py", ".sh")
SHELL_NAME = re.compile(r"[A-Za-z_]\w*")

# One or more names in backticks that are said to be of one code file, such as `FIRST` and `second()` of `lib/a.py`.
CODE_NAME = r"`(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*(?:\([^`]*\))?`\*{0,2}"
CODE_PARTS = re.compile(rf"(?P<names>{CODE_NAME}(?:(?:, and |, | and ){CODE_NAME})*) (?:of|in) (?P<engine>[Tt]he engine's )?(?:the file )?`(?P<file>[\w./~-]+\.(?:py|sh))`")
LAST_NAME = re.compile(r"(\w+)(?:\([^`]*\))?`")

# One or more section names in single stars, each with a capital, which plain emphasis in a sentence has not.
TITLE = r"\*(?!\*)[A-Z0-9][^*`]*\*(?!\*)"
TITLES = rf"(?P<titles>{TITLE}(?:(?:, and |, | and ){TITLE})*)"
ENGINE_FILE = r"(?P<engine>[Tt]he engine's )?`(?P<file>[\w./~-]+\.md)`"
SECTIONS_OF_A_FILE = (
    re.compile(rf"{ENGINE_FILE}(?:,| under|, under)? (?:the )?(?:sections? )?{TITLES}"),
    re.compile(rf"\bsections? {TITLES} (?:of|in) {ENGINE_FILE}"),
)
OWN_SECTIONS = re.compile(rf"\((?:sections? )?{TITLES}(?:, (?:above|below))?\)|\bsections? {TITLES.replace('titles', 'later')},? (?:above|below)\b")
ONE_TITLE = re.compile(r"\*([^*]+)\*")
NAMED_DOCUMENT = re.compile(r"(?<![\w-])((?:[\w.~-]+/)*[\w.~-]+\.md)(?![\w-])")

# HELPERS ---------------------------------------------------------------- #


@lru_cache(maxsize=None)
def code_names(path: Path) -> FrozenSet[str]:
    """Give the names that a code file defines: its functions, classes, arguments, assigned names, keyword names, and texts that are one word, and for a shell script each word of it."""
    if path.suffix != PYTHON_SUFFIX:
        return frozenset(name for line in read_lines(path) for name in SHELL_NAME.findall(line))
    found: Set[str] = set()
    for node in nodes_of(parse_python(path)):
        if isinstance(node, (*FUNCTION_NODES, ast.ClassDef)):
            found.add(node.name)
        elif isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Store):
            found.add(node.id if isinstance(node, ast.Name) else node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.add(node.value)
    return frozenset(found)


@lru_cache(maxsize=None)
def section_names(path: Path) -> FrozenSet[str]:
    """Give the titles of the headings of a document, without the marks of code in them."""
    return frozenset(heading.title.replace("`", "") for heading in headings(read_lines(path)))


def named_code_parts(lines: Sequence[str]) -> List[NamedPart]:
    """List each name that the lines say to be of a code file."""
    return [
        NamedPart(number, match.start(), name, match.group("file"), bool(match.group("engine")))
        for number, line in lines_outside_fences(lines)
        for match in CODE_PARTS.finditer(line)
        for name in LAST_NAME.findall(match.group("names"))
    ]


def named_sections(lines: Sequence[str]) -> List[NamedPart]:
    """List each section that the lines name, of a document they name beside it, or of the document itself."""
    found: List[NamedPart] = []
    for number, line in lines_outside_fences(lines):
        taken: Set[int] = set()
        for pattern in SECTIONS_OF_A_FILE:
            for match in pattern.finditer(line):
                taken.update(range(*match.span()))
                found.extend(NamedPart(number, match.start(), title, match.group("file"), bool(match.group("engine"))) for title in ONE_TITLE.findall(match.group("titles")))
        for match in OWN_SECTIONS.finditer(line):
            if not taken & set(range(*match.span())):
                found.extend(NamedPart(number, match.start(), title, "", False) for title in ONE_TITLE.findall(match.group("titles") or match.group("later")))
    return found


class FileFinder:
    """Find the file that a document names, as its reader does: beside the document, in its module or its part of the engine, and at a root, and last by its name alone in that module or part."""

    def __init__(self, roots: Sequence[Path]) -> None:
        # A module is searched only for its own documents, so it is no root for the others.
        self.roots = [Path(root).resolve() for root in roots if not (Path(root) / MODULE_FILE_NAME).is_file()]
        self.by_name: Dict[Path, Dict[str, List[Path]]] = {}

    def part_of(self, document: Path) -> Optional[Path]:
        """Give the folder of the module or of the part of the engine that holds a document, or None for a document of the engine as a whole."""
        parts = [root / part for root in self.roots for part in ENGINE_PARTS]
        return module_of(document) or next((part for part in parts if part in document.parents), None)

    def named_under(self, folder: Path, name: str) -> List[Path]:
        """List the files of one name under a folder, reading the folder once."""
        if folder not in self.by_name:
            files: Dict[str, List[Path]] = {}
            for path in list_text_files(folder, SEARCHED_SUFFIXES):
                files.setdefault(path.name, []).append(path)
            self.by_name[folder] = files
        return self.by_name[folder].get(name, [])

    def files_for(self, name: str, document: Path, of_engine: bool = False) -> List[Path]:
        """List the files that a name in a document can stand for, or none when no file has it."""
        part = self.part_of(document)
        near = [] if of_engine else [document.parent, *([part, part / FEATURES_FOLDER_NAME, part / DOCS_FOLDER] if part else [])]
        for base in (*near, *self.roots, *(root / DOCS_FOLDER for root in self.roots)):
            if (base / name).is_file():
                return [(base / name).resolve()]
        return [] if "/" in name or part is None else self.named_under(part, name)

# CORE - NAMED PARTS ---------------------------------------------------------------- #


def missing_parts(document: Path, finder: FileFinder) -> List[Tuple[NamedPart, str]]:
    """List each part that a document names and that its file lacks, with what the part is. A file that is not found is not judged here."""
    lines = read_lines(document)
    found: List[Tuple[NamedPart, str]] = []
    for part in named_code_parts(lines):
        files = finder.files_for(part.file, document, part.of_engine)
        if files and not any(part.name in code_names(file) for file in files):
            found.append((part, "name"))
    for part in named_sections(lines):
        files = finder.files_for(part.file, document, part.of_engine) if part.file else [document, *documents_in(lines[part.line - 1], document, finder)]
        if files and not any(part.name.replace("`", "") in section_names(file) for file in files):
            found.append((part, "section"))
    return sorted(found)


def documents_in(text: str, document: Path, finder: FileFinder) -> List[Path]:
    """List the documents that a text of a document names."""
    return [file for name in dict.fromkeys(NAMED_DOCUMENT.findall(text)) for file in finder.files_for(name, document)]


def is_folder_named(document: Path) -> bool:
    """Tell whether the `README.md` beside a `docs/` folder points to that folder as a whole, which counts for each document of a folder with no `README.md` of its own."""
    folder = next(parent for parent in document.parents if parent.name == DOCS_FOLDER)
    if (folder / README_FILE).is_file():
        return False
    return any(f"`{DOCS_FOLDER}/`" in line for line in read_lines(folder.parent / README_FILE))


def unread_documents(files: Sequence[Path], folder: Path, readers: Sequence[Path], finder: FileFinder) -> List[Path]:
    """List the documents of a `docs/` folder among the files that no other document of the files and the readers names, itself or with its whole folder. The `README.md` of such a folder is left out, since whoever opens the folder reads it."""
    named: Dict[Path, Set[Path]] = {}
    for reader in dict.fromkeys(Path(path).resolve() for path in (*files, *readers)):
        for file in documents_in("\n".join(read_lines(reader)), reader, finder):
            named.setdefault(file, set()).add(reader)
    judged = [path for path in map(Path, files) if DOCS_FOLDER in path.relative_to(folder).parent.parts and path.name != README_FILE]
    return [path for path in judged if not named.get(path.resolve(), set()) - {path.resolve()} and not is_folder_named(path)]


def named_part_findings(files: Sequence[Path], folder: Path, roots: Sequence[Path], readers: Sequence[Path] = ()) -> List[Finding]:
    """Report each part that the documents name and that its file lacks, and each document of a `docs/` folder that no other of them and of the readers (more documents) points to, with each path relative to the folder. The roots are the folders that a path is read from: the module's own, and the engine's."""
    finder = FileFinder(roots)
    findings: List[Finding] = []
    unread = set(unread_documents(files, folder, readers, finder))
    for path in map(Path, files):
        label, lines = relative_name(folder, path), read_lines(path)
        if path in unread:
            findings.append(Finding(AUDIT_NAME, label, 0, "no other document points to this document"))
        findings.extend(
            Finding(AUDIT_NAME, label, part.line, f"the {kind} {part.name} is not in {part.file or 'this document'}, in the line \"{excerpt(lines[part.line - 1], part.start)}\"")
            for part, kind in missing_parts(path.resolve(), finder)
        )
    return findings
