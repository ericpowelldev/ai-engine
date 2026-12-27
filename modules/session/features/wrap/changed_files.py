"""The scan of a folder for the files that changed since a time, whoever changed them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator, Optional, Tuple

from baseline.file_names import PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_PATH
from lib.names.system_paths import is_link

# HELPERS ---------------------------------------------------------------- #


def is_wired(folder: Path) -> bool:
    """Tell whether a folder holds a wiring's log, false when it cannot be read."""
    try:
        return (folder / WIRING_LOG_PATH).is_file()
    except OSError:
        return False


def is_scanned(folder: Path, skipped: Optional[Path]) -> bool:
    """Tell whether the scan goes into a folder: not a link, not a dot folder other than a project's module folder, not the skipped folder."""
    try:
        if is_link(folder):
            return False
        if folder.name.startswith(".") and folder.name != PROJECT_MODULE_FOLDER_NAME:
            return False
        return skipped is None or folder.resolve() != skipped
    except (OSError, RuntimeError):
        return False


# CORE - CHANGED FILES ---------------------------------------------------------------- #


def changed_files(folder: Path, since: float, skipped: Optional[Path]) -> Iterator[Tuple[Path, float]]:
    """Yield each file under a folder changed after a time, leaving out what `is_scanned` leaves out, each wired folder, and each file that cannot be read."""
    for current, subfolders, files in os.walk(folder, followlinks=False):
        if is_wired(Path(current)):
            subfolders[:] = []
            continue
        subfolders[:] = [name for name in sorted(subfolders) if is_scanned(Path(current, name), skipped)]
        for name in sorted(files):
            path = Path(current, name)
            try:
                modified = path.stat().st_mtime
            except OSError:
                continue
            if modified > since:
                yield path, modified
