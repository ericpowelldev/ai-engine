"""The inventory of an audit: the files of a module or of the engine that the audits read, the judged audit items as an inventory lists them, and the file that an inventory is written to."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from baseline.file_names import MODULE_FILE_NAME
from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE
from lib.forms.audit_planted import AUDIT_PLANTED_FILE

# CONSTANTS ---------------------------------------------------------------- #

AUDITED_SUFFIXES = (".json", ".md", ".py", ".sh")
CACHE_FOLDER = "__pycache__"
CODE_SUFFIXES = (".py", ".sh")
DOCUMENT_SUFFIXES = (".md",)
FIXTURES_FOLDER = "__fixtures__"
SKIPPED_FOLDERS = frozenset({CACHE_FOLDER, "node_modules"})
# What an audit is told of a target, which only an audit that asks for it reads: the planted pieces and the exceptions of its `audit/` folder.
SET_APART_FILES = (AUDIT_EXCEPTIONS_FILE, AUDIT_PLANTED_FILE)
TESTS_FOLDER = "__tests__"
DOCS_FOLDER = "docs"
MAINTENANCE_FILE = "MAINTENANCE.md"
TEXT_SUFFIXES = (".cfg", ".css", ".html", ".ini", ".js", ".json", ".md", ".py", ".sh", ".toml", ".ts", ".tsv", ".txt", ".yaml", ".yml")
TEST_FILE_PREFIX = "test_"

# HELPERS ---------------------------------------------------------------- #


def module_of(document: Path) -> Optional[Path]:
    """Give the folder of the module that holds a document, or None for a document of no module."""
    return next((folder for folder in document.parents if (folder / MODULE_FILE_NAME).is_file()), None)


def part_of(file: Path, engine_root: Path) -> str:
    """Give the first folder under the engine's root that holds a file, with nothing for a file at the root or outside the engine."""
    try:
        places = file.relative_to(engine_root).parts[:-1]
    except ValueError:
        return ""
    return places[0] if places else ""


def read_text_or_empty(path: Path) -> str:
    """Read a file as text, giving an empty text for one that cannot be read or is not text."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


# CORE - FILES ---------------------------------------------------------------- #


def list_text_files(
    folder: Path,
    suffixes: Iterable[str] = TEXT_SUFFIXES,
    with_fixtures: bool = False,
    with_tests: bool = True,
    left_out: Sequence[Path] = (),
    with_set_apart: bool = False,
) -> List[Path]:
    """List the files of a folder with one of the suffixes in path order, never entering caches, hidden folders, or the folders left out, and entering tests and fixtures, and listing the files set apart, only when asked."""
    wanted = tuple(suffixes)
    skipped = {Path(path) for path in left_out}
    files: List[Path] = []
    for current, folders, names in os.walk(folder):
        here = Path(current)
        folders[:] = sorted(name for name in folders if _is_entered(here / name, with_fixtures, with_tests, skipped))
        files.extend(here / name for name in sorted(names) if name.endswith(wanted) and (with_set_apart or not is_set_apart(here / name)))
    return files


def is_set_apart(path: Path) -> bool:
    """Tell whether a file holds the planted pieces or the exceptions of an audit."""
    return Path(*Path(path).parts[-2:]) in SET_APART_FILES


def _is_entered(folder: Path, with_fixtures: bool, with_tests: bool, left_out: set) -> bool:
    """Tell whether a folder is read: not a cache or a hidden folder, not left out, and a tests or fixtures folder only when asked."""
    name = folder.name
    if name in SKIPPED_FOLDERS or name.startswith(".") or folder in left_out:
        return False
    if name == TESTS_FOLDER:
        return with_tests
    return with_fixtures if name == FIXTURES_FOLDER else True


def relative_name(folder: Path, path: Path) -> str:
    """Give the path of a file inside a folder, with forward slashes."""
    return Path(path).relative_to(folder).as_posix()


def list_audited_files(
    folder: Path,
    suffixes: Optional[Iterable[str]] = AUDITED_SUFFIXES,
    skip_tests: bool = False,
    left_out: Sequence[Path] = (),
    with_set_apart: bool = False,
) -> List[Path]:
    """List the files of a folder with one of the suffixes (every file when `suffixes` is None), each folder's own files in name order before its subfolders', leaving out caches, hidden folders, fixtures, the folders left out, the files set apart unless asked for, and with `skip_tests` the tests."""
    skipped = {CACHE_FOLDER, FIXTURES_FOLDER} | ({TESTS_FOLDER} if skip_tests else set())
    skipped_folders = {Path(path) for path in left_out}
    wanted = None if suffixes is None else tuple(suffixes)
    files: List[Path] = []
    for current, folders, names in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in skipped and not name.startswith(".") and Path(current) / name not in skipped_folders)
        paths = [Path(current) / name for name in sorted(names) if wanted is None or name.endswith(wanted)]
        files.extend(path for path in paths if with_set_apart or not is_set_apart(path))
    return files


def read_lines(path: Path) -> List[str]:
    """Read a file as lines, giving no lines when it cannot be read."""
    try:
        return Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return []


def read_audited_files(folder: Path, paths: Sequence[Path]) -> List[Tuple[str, str]]:
    """Read each file as (path relative to the folder, text), in the order given, with an unreadable file as an empty text."""
    files: List[Tuple[str, str]] = []
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        files.append((Path(path).relative_to(folder).as_posix(), text))
    return files
