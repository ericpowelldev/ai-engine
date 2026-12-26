"""The cleanup of the session folders: the session's own folder is marked as used, and each other folder that started too long ago, with no file written since, is removed."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

from lib.files.files import remove_folder, write_whole
from lib.names.system_paths import is_link
from lib.sessions.folders import find_session_folder, is_valid_session_id, session_folders, started_of

# CONSTANTS ---------------------------------------------------------------- #

# The file that a session's start writes in the session's own folder, so that a resumed session's folder counts as used.
USED_FILE_NAME = "used"
SECONDS_PER_DAY = 86400

# HELPERS ---------------------------------------------------------------- #


def mark_used(folder: Path) -> None:
    """Write the file that marks a session's folder as used now, leaving a folder that cannot be written as it is."""
    try:
        write_whole(folder / USED_FILE_NAME, "")
    except OSError:
        pass


def is_written_since(folder: Path, since: float) -> bool:
    """Tell whether a file or a link at any depth of a folder was written since a time, following no link. Folder times do not count, and a folder that cannot be read whole counts as written."""
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_dir() and not is_link(entry.path):
                    if is_written_since(Path(entry.path), since):
                        return True
                elif os.lstat(entry.path).st_mtime >= since:
                    return True
    except OSError:
        return True
    return False


# CORE - CLEANUP ---------------------------------------------------------------- #


def remove_unused_folders(sessions_folder: Path, own_folder: Optional[Path], limit: float) -> None:
    """Remove each session folder but the own one that started before the limit and in which nothing was written since, looking inside only the folders that old. What cannot be removed stays."""
    for folder in session_folders(sessions_folder):
        if folder != own_folder and started_of(folder) < limit and not is_written_since(folder, limit):
            remove_folder(folder, ignore_errors=True)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def clean_session_folders(sessions_folder: Path, session_id: str, unused_days: int, now: Optional[float] = None) -> None:
    """Mark the session's own folder as used, when it has one, and remove the other folders unused for more than the days. An identifier that is not valid removes nothing, since the own folder cannot be told."""
    if not is_valid_session_id(session_id):
        return
    own_folder = find_session_folder(sessions_folder, session_id)
    if own_folder is not None:
        mark_used(own_folder)
    limit = (time.time() if now is None else now) - unused_days * SECONDS_PER_DAY
    remove_unused_folders(sessions_folder, own_folder, limit)
