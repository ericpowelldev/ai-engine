"""Unwire: undo what every wiring's log under a wired root lists, and leave every other file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.wired_folder.log import WiringLog, read_log
from baseline.wired_folder.target import resolve_target
from lib.files.files import remove_empty_parents

# CONSTANTS ---------------------------------------------------------------- #

SOURCE_NAME = "unwire"

# HELPERS ---------------------------------------------------------------- #


def _remove_logged_files(log: WiringLog, folder: Path, issues: Issues, removed: List[str], dry_run: bool) -> None:
    """Remove each logged file or link that is inside the folder, reporting a path that cannot be removed. A link goes, never its target."""
    root = folder.resolve()
    for relative in log.file_paths():
        try:
            target = resolve_target(root, relative)
            if target.is_symlink() or target.is_file():
                if not dry_run:
                    target.unlink()
                removed.append(str(target))
        except (OSError, ValueError) as error:  # a path that leads outside, a NUL byte, or an OS error is a wiring issue
            issues.add(SOURCE_NAME, f"{relative!r} is left alone: {error}")
            continue
        if not dry_run:
            remove_empty_parents(target.parent, root)


def _remove_log(log_path: Path, issues: Issues, removed: List[str], dry_run: bool) -> bool:
    """Remove the log itself, counting one that is already gone as done, and give False when it cannot be removed."""
    if not dry_run:
        try:
            log_path.unlink(missing_ok=True)
        except (OSError, ValueError) as error:
            issues.add(SOURCE_NAME, f"{log_path} was not removed: {error}")
            return False
    removed.append(str(log_path.parent.resolve() / log_path.name))
    return True


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def unwire_folder(log_path: Path, stop_root: Path, issues: Issues, removed: List[str], dry_run: bool = False) -> None:
    """Unwire one wired folder from its log: the files, then the log and the empty folders. A dry run only lists the removals."""
    log = read_log(log_path)
    if log is None:
        issues.add(SOURCE_NAME, f"{log_path} cannot be read and is left alone")
        return
    folder = log_path.parent
    _remove_logged_files(log, folder, issues, removed, dry_run)
    if _remove_log(log_path, issues, removed, dry_run) and not dry_run:
        remove_empty_parents(folder.resolve(), Path(stop_root).resolve())


def unwire_all(wired_root: Path, issues: Issues) -> List[str]:
    """Unwire every wiring's log in the layout `<wired root>/<brand>/<name>/`, and give the absolute paths removed."""
    removed: List[str] = []
    try:
        log_paths = sorted(Path(wired_root).glob(f"*/*/{WIRING_LOG_FILE_NAME}"))
    except (OSError, ValueError) as error:
        issues.add(SOURCE_NAME, f"the search for logs under {wired_root} failed: {error}")
        return removed
    for log_path in log_paths:
        unwire_folder(log_path, Path(wired_root), issues, removed)
    return removed
