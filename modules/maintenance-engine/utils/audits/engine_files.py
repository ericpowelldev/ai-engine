"""List the files and the module folders of an engine that the scripted audits read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Sequence

from baseline.file_names import MODULES_FOLDER_NAME
from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER
from lib.audits.neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

CODE_SUFFIXES = (".py", ".sh")
DOCUMENT_SUFFIXES = (".md",)
SKIPPED_FOLDERS = frozenset({CACHE_FOLDER, "node_modules"})
TEXT_SUFFIXES = (".cfg", ".css", ".html", ".ini", ".js", ".json", ".md", ".py", ".sh", ".toml", ".ts", ".tsv", ".txt", ".yaml", ".yml")
UTILS_FOLDER = "utils"

# The fixtures of these audits hold planted faults, so no audit reads them. Their path inside an engine is the path inside this module's own engine.
AUDITS_FOLDER = Path(__file__).resolve().parent
MODULE_FOLDER = AUDITS_FOLDER.parents[1]
PLANTED_FIXTURES = MODULE_FOLDER.relative_to(MODULE_FOLDER.parents[1]) / FIXTURES_FOLDER / AUDITS_FOLDER.relative_to(MODULE_FOLDER)

# HELPERS ---------------------------------------------------------------- #


def is_skipped_name(name: str) -> bool:
    """Tell whether a folder is never read: a cache, or a hidden folder."""
    return name in SKIPPED_FOLDERS or name.startswith(".")


def is_within(path: Path, limits: Sequence[Path]) -> bool:
    """Tell whether a path is one of the limits or lies under one, and true for every path when there is no limit."""
    return not limits or any(path == limit or limit in path.parents for limit in limits)


def touches(path: Path, limits: Sequence[Path]) -> bool:
    """Tell whether a folder or file is inside a limit or holds one, and true for every path when there is no limit."""
    return not limits or any(path == limit or limit in path.parents or path in limit.parents for limit in limits)


def keeps_folder(folder: Path, with_fixtures: bool, with_tests: bool) -> bool:
    """Tell whether a folder is read: caches and hidden folders never are, tests and fixtures only when asked, and never the planted fixtures of these audits."""
    name = folder.name
    if is_skipped_name(name) or folder.as_posix().endswith(f"/{PLANTED_FIXTURES.as_posix()}"):
        return False
    if name == TESTS_FOLDER:
        return with_tests
    if name == FIXTURES_FOLDER:
        return with_fixtures
    return True


# CORE - ENGINE FILES ---------------------------------------------------------------- #


def list_engine_files(
    root: Path,
    suffixes: Iterable[str] = TEXT_SUFFIXES,
    with_fixtures: bool = False,
    limits: Sequence[Path] = (),
    with_tests: bool = True,
) -> List[Path]:
    """List the files of a folder with one of the suffixes, in path order, inside the limits."""
    wanted = tuple(suffixes)
    files: List[Path] = []
    for current, folders, names in os.walk(root):
        here = Path(current)
        folders[:] = sorted(name for name in folders if keeps_folder(here / name, with_fixtures, with_tests))
        files.extend(here / name for name in sorted(names) if name.endswith(wanted) and is_within(here / name, limits))
    return files


def module_folders(root: Path) -> List[Path]:
    """List the folders of the engine's `modules/`, in name order, leaving out caches and hidden folders."""
    folder = Path(root) / MODULES_FOLDER_NAME
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if path.is_dir() and not is_skipped_name(path.name))


def brand_folders(module: Path) -> List[Path]:
    """List the folders of a module's `wiring/` for one brand each, in name order: every folder but the shared one, caches, and hidden folders."""
    wiring = Path(module) / WIRING_FOLDER
    if not wiring.is_dir():
        return []
    return sorted(path for path in wiring.iterdir() if path.is_dir() and path.name != SHARED_WIRING_FOLDER and not is_skipped_name(path.name))


def relative_name(root: Path, path: Path) -> str:
    """Give the path of a file inside the engine, with forward slashes."""
    return path.relative_to(root).as_posix()
