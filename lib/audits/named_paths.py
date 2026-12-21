"""The audit `named_paths`: a path in backticks that a document names and that does not exist, relative to the document, to the folders that hold it (a module, the engine), or to the root given."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import os
from pathlib import Path
from typing import List, Sequence, Set, Tuple

from lib.audits.file_name_literals import file_name_values
from lib.audits.findings import Finding
from lib.audits.inventory import SKIPPED_FOLDERS, TEXT_SUFFIXES, read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "named_paths"
BACKTICKED = re.compile(r"`([^`\n]+)`")
FENCE_START = "```"
MODULES_FOLDER = "modules"
NAMES_FILE_PARTS = ("baseline", "file_names.py")
NOT_A_PATH_CHARACTERS = ("<", "*", "{", " ", '"', "'", ":")
OUTSIDE_STARTS = ("/", "~")
URL_MARK = "://"

# HELPERS ---------------------------------------------------------------- #


def looks_like_path(text: str) -> bool:
    """Tell whether a backticked text reads as the path of a file or folder: it holds a slash or ends in a known suffix, and holds no placeholder mark, wildcard, or space."""
    if not text or URL_MARK in text or any(mark in text for mark in NOT_A_PATH_CHARACTERS):
        return False
    return "/" in text or text.endswith(TEXT_SUFFIXES)


def backticked_paths(lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the line number and the text of each backticked path in the lines, leaving out fenced blocks and the anchor of a link."""
    found: List[Tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(lines, start=1):
        if line.lstrip().startswith(FENCE_START):
            fenced = not fenced
            continue
        if fenced:
            continue
        for match in BACKTICKED.finditer(line):
            text = match.group(1).split("#", 1)[0]
            if looks_like_path(text):
                found.append((number, text))
    return found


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


def engine_names(roots: Sequence[Path]) -> Set[str]:
    """Read the file and folder names that the names file of each root states, when the root holds one."""
    found: Set[str] = set()
    for root in roots:
        found |= file_name_values(Path(root).joinpath(*NAMES_FILE_PARTS))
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
    """List the module folders under the roots, since a document names a path inside a module for any module."""
    return [folder for root in roots for folder in sorted(Path(root, MODULES_FOLDER).glob("*")) if folder.is_dir()]


def exists_anywhere(text: str, document: Path, roots: Sequence[Path]) -> bool:
    """Tell whether a path exists relative to the document's folder, to one of the roots, or to a module under one of them."""
    return any((base / text).exists() for base in (document.parent, *roots, *module_folders(roots)))


class PathJudge:
    """Judge whether a backticked path is broken, reading the engine's names and the names under the roots once and only when needed."""

    def __init__(self, roots: Sequence[Path]) -> None:
        self.roots = list(roots)
        self.generic: Set[str] = set()
        self.present: Set[str] = set()
        self.loaded = False

    def load(self) -> None:
        """Read the engine's names and the names under the roots, once."""
        if not self.loaded:
            self.generic = engine_names(self.roots)
            self.present = names_under(self.roots)
            self.loaded = True

    def is_generic(self, text: str) -> bool:
        """Tell whether a text is a generic name or a path for any place, which names no one file."""
        parts = path_parts(text)
        if is_outside_or_numeric(text) or is_generic_head(parts):
            return True
        if len(parts) > 1:
            return False
        self.load()
        return is_bare_suffix(parts[0]) or parts[0] in self.generic or parts[0] in self.present

    def is_broken(self, text: str, document: Path) -> bool:
        """Tell whether a path names a place that exists nowhere and that is not generic."""
        return not exists_anywhere(text, document, self.roots) and not self.is_generic(text)


# CORE - NAMED PATHS ---------------------------------------------------------------- #


def named_path_findings(files: Sequence[Path], folder: Path, roots: Sequence[Path]) -> List[Finding]:
    """Report each backticked path of the documents that exists relative to neither its document nor one of the roots, with each document's path relative to the folder, leaving out a generic name: one part that is an engine file or folder name or that exists somewhere under the roots, a suffix alone, a path outside the engine, a path in a hidden folder, and a path that starts with a placeholder."""
    findings: List[Finding] = []
    judge = PathJudge(roots)
    for document in map(Path, files):
        label = relative_name(folder, document)
        for number, text in backticked_paths(read_lines(document)):
            if judge.is_broken(text, document):
                findings.append(Finding(AUDIT_NAME, label, number, f"the path {text} does not exist relative to the document, its module, or the engine's root"))
    return findings
