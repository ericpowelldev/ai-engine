"""Unwire: undo what the wiring's log of each wired folder of a profile lists, and leave every other file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from baseline.file_names import LOCAL_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.location import wired_folders_in
from baseline.features.wired_folder.log import WiringLog, read_log
from baseline.features.wired_folder.target import resolve_target
from lib.files.files import once_closed, remove_empty_parents

# CONSTANTS ---------------------------------------------------------------- #

SOURCE_NAME = "unwire"

# HELPERS ---------------------------------------------------------------- #


def _remove_logged_files(log: WiringLog, folder: Path, issues: Issues, removed: List[str]) -> None:
    """Remove each logged file or link that is inside the folder, reporting a path that cannot be removed. A link goes, never its target."""
    root = folder.resolve()
    for relative in log.file_paths():
        try:
            target = resolve_target(root, relative)
            if target.is_symlink() or target.is_file():
                once_closed(target.unlink)
                removed.append(str(target))
        except (OSError, ValueError) as error:  # a path that leads outside, a NUL byte, or an OS error is a wiring issue
            issues.add(SOURCE_NAME, f"{relative!r} is left alone: {error}")
            continue
        remove_empty_parents(target.parent, root)


def _remove_log(log_path: Path, issues: Issues, removed: List[str]) -> bool:
    """Remove the log itself, counting one that is already gone as done, and give False when it cannot be removed."""
    try:
        once_closed(lambda: log_path.unlink(missing_ok=True))
    except (OSError, ValueError) as error:
        issues.add(SOURCE_NAME, f"{log_path} was not removed: {error}")
        return False
    removed.append(str(log_path.parent.resolve() / log_path.name))
    return True


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def unwire_folder(wired_folder: Path, stop_root: Path, issues: Issues, removed: List[str]) -> None:
    """Unwire one wired folder from its log: the files, then the log and the empty folders."""
    log_path = wired_folder / WIRING_LOG_PATH
    log = read_log(log_path)
    if log is None:
        issues.add(SOURCE_NAME, f"{log_path} cannot be read and is left alone")
        return
    _remove_logged_files(log, wired_folder, issues, removed)
    if _remove_log(log_path, issues, removed):
        remove_empty_parents(log_path.parent.resolve(), Path(stop_root).resolve())


def unwire_wired_folders(profile_folder: Path, brand: Optional[str], issues: Issues) -> List[str]:
    """Unwire every wired folder of a profile, its own and each project's, only those of one brand when it is named, and give the absolute paths removed. Empty folders go up to the profile's `.local/`."""
    removed: List[str] = []
    stop_root = Path(profile_folder) / LOCAL_FOLDER_NAME
    try:
        folders = wired_folders_in(profile_folder, brand)
    except (OSError, ValueError) as error:
        issues.add(SOURCE_NAME, f"the search for logs under {stop_root} failed: {error}")
        return removed
    for folder in folders:
        unwire_folder(folder, stop_root, issues, removed)
    return removed
