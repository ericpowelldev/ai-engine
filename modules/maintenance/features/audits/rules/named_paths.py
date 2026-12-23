"""The audit `named_paths`: a path in backticks that a document names and that does not exist, relative to the document, to the folders that hold it (a module, the engine), to an example, or to the root given, and that no code names as a file it writes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path
from typing import Any, List, Optional, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import BASELINE_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME
from lib.documents.fences import fenced_line_indexes

from .document_text import BACKTICKED
from .findings import Finding, excerpt
from .files import SKIPPED_FOLDERS, TEXT_SUFFIXES, list_text_files, module_of, read_lines, relative_name
from .names_file import file_name_values
from .python_code import PYTHON_SUFFIXES, docstring_nodes, nodes_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "named_paths"
EXAMPLES_FOLDER = "examples"
NAMES_FILE_PARTS = (BASELINE_FOLDER_NAME, "file_names.py")
NOT_A_PATH_CHARACTERS = ("<", "*", "{", " ", '"', "'", ":")
OPTIONS_FIELD = "options"
OUTSIDE_STARTS = ("/", "~")
PATH_IN_A_FENCE = re.compile(r"[\w.-]+(?=/)|(?<=/)[\w.-]+")
URL_MARK = "://"

# The suffixes of the documents and the code of a module, which a document of another module cannot name by a path alone.
OWN_SUFFIXES = (".md", ".py")

# HELPERS ---------------------------------------------------------------- #


def looks_like_path(text: str) -> bool:
    """Tell whether a backticked text reads as the path of a file or folder: it holds a slash or ends in a known suffix, and holds no placeholder mark, wildcard, or space."""
    if not text or URL_MARK in text or any(mark in text for mark in NOT_A_PATH_CHARACTERS):
        return False
    return "/" in text or text.endswith(TEXT_SUFFIXES)


def backticked_paths(lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the line number and the text of each backticked path in the lines, leaving out fenced blocks and the anchor of a link."""
    fenced = fenced_line_indexes(lines)
    texts = ((index + 1, match.group(1).split("#", 1)[0]) for index, line in enumerate(lines) if index not in fenced for match in BACKTICKED.finditer(line))
    return [(number, text) for number, text in texts if looks_like_path(text)]


def fenced_names(lines: Sequence[str]) -> Set[str]:
    """Give the parts of each path that a code fence of the lines shows, which are the made-up names of the document's own example."""
    return {name for index in fenced_line_indexes(lines) for name in PATH_IN_A_FENCE.findall(lines[index])}


def path_parts(text: str) -> List[str]:
    """Split a path into its parts, a trailing slash ignored."""
    return text.rstrip("/").split("/")


def is_outside_or_numeric(text: str) -> bool:
    """Tell whether a text points outside the engine (an absolute or home path) or is made of digits only, such as a ratio."""
    return text.startswith(OUTSIDE_STARTS) or all(part.isdigit() for part in path_parts(text))


def is_bare_suffix(name: str) -> bool:
    """Tell whether a single name is a file suffix alone, such as `.md`, which names a kind of file and no file."""
    return name.startswith(".") and name.count(".") == 1 and name in TEXT_SUFFIXES


def is_generic_head(parts: Sequence[str]) -> bool:
    """Tell whether a path starts in a hidden folder, which the engine or an architect makes at run time and a document names for any place."""
    return len(parts) > 1 and parts[0].startswith(".") and parts[0] not in (".", "..")


def texts_of_code(roots: Sequence[Path]) -> Set[str]:
    """Give each text that the Python files under the roots state, tests and docstrings left out, and the paths of each root's names file whole."""
    found: Set[str] = set()
    for root in dict.fromkeys(Path(root).resolve() for root in roots):
        found |= file_name_values(root.joinpath(*NAMES_FILE_PARTS))
        for path in list_text_files(root, PYTHON_SUFFIXES, with_tests=False):
            tree = parse_python(path)
            skipped = docstring_nodes(tree)
            found.update(node.value for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped)
    return found


def names_under(roots: Sequence[Path]) -> Set[str]:
    """List the name of every file and folder under the roots, leaving out caches and hidden folders."""
    found: Set[str] = set()
    for root in roots:
        for _current, folders, names in os.walk(root):
            folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS and not name.startswith(".")]
            found.update(folders)
            found.update(names)
    return found


def module_folders(roots: Sequence[Path]) -> List[Path]:
    """List the module folders under the roots, since a document of the engine names a path inside a module for any module."""
    return [folder for root in roots for folder in sorted(Path(root, MODULES_FOLDER_NAME).glob("*")) if folder.is_dir()]


def example_folders(roots: Sequence[Path]) -> List[Path]:
    """List every folder of the examples under the roots, since the documents of the engine take their example paths from there."""
    return [Path(current) for root in roots for current, _folders, _names in os.walk(Path(root, EXAMPLES_FOLDER))]


def item_folders(modules: Sequence[Path]) -> List[Path]:
    """List the folder of each feature and of each item of some modules, since a document names a path inside one for any of them."""
    return [folder for module in modules for pattern in (f"{FEATURES_FOLDER_NAME}/*", "content/*/*") for folder in sorted(module.glob(pattern)) if folder.is_dir()]


def names_an_option(text: str, module: Optional[Path]) -> bool:
    """Tell whether a dotted name is an option of the document's module, such as one whose last part is also a file suffix."""
    if module is None or "/" in text:
        return False
    try:
        found: Any = json.loads((module / MODULE_FILE_NAME).read_text(encoding="utf-8")).get(OPTIONS_FIELD)
    except (OSError, ValueError, AttributeError):
        return False
    for key in text.split("."):
        found = found.get(key) if isinstance(found, dict) else None
    return found is not None


class PathJudge:
    """Judge whether a backticked path is broken, reading the names under the roots and the texts of their code once and only when needed."""

    def __init__(self, roots: Sequence[Path]) -> None:
        self.roots = [Path(root) for root in roots]
        self.modules = module_folders(self.roots)
        self.examples = example_folders(self.roots)
        self.present: Set[str] = set()
        self.stated: Set[str] = set()
        self.stated_parts: Set[str] = set()
        self.loaded = False

    def load(self) -> None:
        """Read the names under the roots and the texts of their code, once."""
        if not self.loaded:
            self.present = names_under(self.roots)
            self.stated = {text.strip("/") for text in texts_of_code(self.roots)}
            self.stated_parts = {part for text in self.stated for part in text.split("/")}
            self.loaded = True

    def exists(self, text: str, document: Path, line: str) -> bool:
        """Tell whether a path exists relative to the document's folder, to its module, to a root, to an example, or to a module or a part of one. A document or code of another module than the document's own counts only when the line names that module."""
        own = module_of(document)
        near = [document.parent, *self.roots, *([own, own / FEATURES_FOLDER_NAME, *item_folders([own])] if own else [])]
        others = [module for module in self.modules if own is None or not text.endswith(OWN_SUFFIXES) or module.name in line]
        return any((base / text).exists() for base in (*near, *others, *item_folders(others), *self.examples))

    def is_stated(self, text: str) -> bool:
        """Tell whether code states a path, whole or as the start or the end of a longer one, which makes it a file or folder that the code writes or an agent keeps. A path into a folder of the roots is none: it exists or is broken."""
        self.load()
        path = text.rstrip("/")
        if "/" not in path:
            return path in self.stated_parts
        if any((root / path_parts(path)[0]).exists() for root in self.roots):
            return False
        return any(stated == path or stated.startswith(path + "/") or stated.endswith("/" + path) for stated in self.stated)

    def is_generic(self, text: str) -> bool:
        """Tell whether a text is a generic name or a path for any place, which names no one file."""
        parts = path_parts(text)
        if is_outside_or_numeric(text) or is_generic_head(parts):
            return True
        if len(parts) > 1:
            return False
        self.load()
        return is_bare_suffix(parts[0]) or parts[0] in self.present

    def is_broken(self, text: str, document: Path, lines: Sequence[str], number: int) -> bool:
        """Tell whether a path of a document's line names a place that exists nowhere, that no code states, and that is no option and no name of the document's own example."""
        if self.is_generic(text) or self.exists(text, document, lines[number - 1]) or self.is_stated(text):
            return False
        return not names_an_option(text, module_of(document)) and text.rstrip("/") not in fenced_names(lines)

# CORE - NAMED PATHS ---------------------------------------------------------------- #


def named_path_findings(files: Sequence[Path], folder: Path, roots: Sequence[Path]) -> List[Finding]:
    """Report each backticked path of the documents that names no place `PathJudge` knows, with each document's path relative to the folder."""
    findings: List[Finding] = []
    judge = PathJudge(roots)
    for document in map(Path, files):
        label, lines = relative_name(folder, document), read_lines(document)
        for number, text in backticked_paths(lines):
            if judge.is_broken(text, document, lines, number):
                findings.append(Finding(AUDIT_NAME, label, number, f"the path {text} does not exist relative to the document, its module, or the engine's root, in the line \"{excerpt(lines[number - 1].strip(), lines[number - 1].strip().index(text))}\""))
    return findings
