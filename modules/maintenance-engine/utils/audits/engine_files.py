"""List the files of an engine outside its `modules/` that the scripted audits read, and the folders of its modules."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Sequence

from baseline.file_names import MODULES_FOLDER_NAME
from lib.audits.inventory import CACHE_FOLDER, TEXT_SUFFIXES, list_text_files

# HELPERS ---------------------------------------------------------------- #


def is_skipped_name(name: str) -> bool:
    """Tell whether a folder is never read: a cache, or a hidden folder."""
    return name == CACHE_FOLDER or name.startswith(".")


def is_within(path: Path, limits: Sequence[Path]) -> bool:
    """Tell whether a path is one of the limits or lies under one, and true for every path when there is no limit."""
    return not limits or any(path == limit or limit in path.parents for limit in limits)


# CORE - ENGINE FILES ---------------------------------------------------------------- #


def list_engine_files(
    root: Path,
    suffixes: Iterable[str] = TEXT_SUFFIXES,
    with_fixtures: bool = False,
    limits: Sequence[Path] = (),
    with_tests: bool = True,
) -> List[Path]:
    """List the files of the engine outside `modules/` with one of the suffixes, in path order, inside the limits."""
    files = list_text_files(root, suffixes, with_fixtures, with_tests, left_out=[Path(root) / MODULES_FOLDER_NAME])
    return [path for path in files if is_within(path, limits)]


def module_folders(root: Path) -> List[Path]:
    """List the folders of the engine's `modules/`, in name order, leaving out caches and hidden folders."""
    folder = Path(root) / MODULES_FOLDER_NAME
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if path.is_dir() and not is_skipped_name(path.name))
