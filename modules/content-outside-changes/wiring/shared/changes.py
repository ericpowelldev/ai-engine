"""Find the changes made outside the wiring in a wired folder, by comparing it with the fingerprints of the previous wiring's log."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

from baseline.wired_folder.log import WiringLog, fingerprint
from lib.files.files import TEMPORARY_PREFIX, TEMPORARY_SUFFIX

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class OutsideChange:
    """One file changed outside the wiring: its path relative to the wired folder, the change, and the module that the previous log names for it, empty for an added file."""

    path: str
    change: str
    module: str = ""


# CONSTANTS ---------------------------------------------------------------- #

CHANGE_ADDED = "added"
CHANGE_CHANGED = "changed"
CHANGE_REMOVED = "removed"

# HELPERS ---------------------------------------------------------------- #


def _is_temporary(name: str) -> bool:
    """Tell whether a name is that of a leftover temporary file of a whole write."""
    return name.startswith(TEMPORARY_PREFIX) and name.endswith(TEMPORARY_SUFFIX)


def _fingerprint_on_disk(target: Path) -> Optional[str]:
    """Give the fingerprint of a file on the disk, or None when it is no file or cannot be read."""
    if target.is_symlink() or not target.is_file():
        return None
    try:
        return fingerprint(target.read_bytes())
    except OSError:
        return None


def _compared_files(previous: WiringLog) -> Dict[str, dict]:
    """Map each logged path that has a fingerprint to its log entry."""
    return {item["path"]: item for item in previous.files if isinstance(item.get("sha256"), str)}


def _walked_subfolders(logged_paths: Iterable[str]) -> List[str]:
    """List the top-level subfolders of the wired folder that hold a logged file."""
    return sorted({path.split("/", 1)[0] for path in logged_paths if "/" in path})


def _added_files(wired_folder: Path, subfolder: str, logged: Set[str]) -> List[str]:
    """List the files of a whole subfolder tree that the log does not list, as paths relative to the wired folder."""
    added = []
    for folder, _names, files in os.walk(wired_folder / subfolder):
        for name in files:
            relative = (Path(folder) / name).relative_to(wired_folder).as_posix()
            if relative not in logged and not _is_temporary(name):
                added.append(relative)
    return added


def matches_any_pattern(path: str, patterns: Iterable[str]) -> bool:
    """Tell whether a path of the wired folder matches one of the shell patterns, where `*` also matches across folders."""
    return any(fnmatchcase(path, pattern) for pattern in patterns)


# CORE - OUTSIDE CHANGES ---------------------------------------------------------------- #


def find_outside_changes(wired_folder: Path, previous: Optional[WiringLog], ignore: Iterable[str] = ()) -> List[OutsideChange]:
    """List the changed, removed, and added files of a wired folder by path, leaving out each path that matches a pattern of `ignore`. A wired folder with no previous log has none."""
    if previous is None:
        return []
    changes: List[OutsideChange] = []
    for path, item in _compared_files(previous).items():
        target = wired_folder / path
        actual = _fingerprint_on_disk(target)
        module = str(item.get("module", ""))
        if actual is None and not os.path.lexists(target):
            changes.append(OutsideChange(path, CHANGE_REMOVED, module))
        elif actual != item["sha256"]:
            changes.append(OutsideChange(path, CHANGE_CHANGED, module))
    logged = set(previous.file_paths())
    for subfolder in _walked_subfolders(logged):
        changes += [OutsideChange(path, CHANGE_ADDED) for path in _added_files(wired_folder, subfolder, logged)]
    ignored = list(ignore)
    return sorted((change for change in changes if not matches_any_pattern(change.path, ignored)), key=lambda change: change.path)
