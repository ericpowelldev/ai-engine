"""The loaded log of a session: the names of the skills a session loaded, in the file `loaded-log.json` of the session's folder, with adding a name under a lock and clearing old logs."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable, List, Optional

from lib.files.files import once_closed, write_whole
from lib.files.lock_folder import acquire_lock, release_lock
from lib.sessions.folders import find_session_folder, make_session_folder, session_folders

# CONSTANTS ---------------------------------------------------------------- #

LOADED_LOG_FILE_NAME = "loaded-log.json"
LOADED_KEY = "loaded"

# The lock folder beside the log, with its owner: a call that takes it may change the log, and removes it when done.
LOCK_FOLDER_NAME = "loaded-log.lock"
# How long a call waits for the lock, and the age after which a lock whose owner cannot be told is broken.
LOCK_WAIT_SECONDS = 2
STALE_LOCK_SECONDS = 30

# A character that a loaded name never keeps: a name is letters, digits, colons, hyphens, and underscores.
NAME_UNSAFE_CHARACTER = re.compile(r"[^A-Za-z0-9:_-]")
SECONDS_PER_DAY = 86400

# HELPERS ---------------------------------------------------------------- #


def _write_names(path: Path, names: List[str]) -> None:
    """Write the log whole, so that a reader never sees half a file."""
    write_whole(path, json.dumps({LOADED_KEY: names}) + "\n")


# CORE - LOADED LOG ---------------------------------------------------------------- #


def clean_name(name: object) -> str:
    """Give a loaded name with every character other than letters, digits, colons, hyphens, and underscores left out, or empty for no text."""
    return NAME_UNSAFE_CHARACTER.sub("", name) if isinstance(name, str) else ""


def read_loaded(folder: Path) -> List[str]:
    """Read the names that a session's folder's loaded log lists, empty when the log is missing or not in its form."""
    try:
        data = json.loads((Path(folder) / LOADED_LOG_FILE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    names = data.get(LOADED_KEY) if isinstance(data, dict) else None
    return [name for name in names if isinstance(name, str)] if isinstance(names, list) else []


def add_loaded(sessions_folder: Path, session_id: str, name: str, wait_seconds: float = LOCK_WAIT_SECONDS, clock: Callable[[], float] = time.time) -> bool:
    """Add a name to a session's loaded log under the lock, unless it is listed, and tell whether the log lists it now. A stale lock is broken. Nothing is written for an invalid session, an empty name, or a lock that cannot be had."""
    if not name:
        return False
    try:
        folder = make_session_folder(Path(sessions_folder), session_id)
    except OSError:
        return False
    if folder is None:
        return False
    lock = folder / LOCK_FOLDER_NAME
    if not acquire_lock(lock, wait_seconds, STALE_LOCK_SECONDS, clock):
        return False
    try:
        names = read_loaded(folder)
        if name not in names:
            _write_names(folder / LOADED_LOG_FILE_NAME, [*names, name])
        return True
    except OSError:
        return False
    finally:
        release_lock(lock)


def clear_session_log(sessions_folder: Path, session_id: str) -> None:
    """Remove a session's loaded log and its lock, leaving a missing one, or one that cannot be removed, as it is."""
    folder = find_session_folder(Path(sessions_folder), session_id)
    if folder is None:
        return
    try:
        once_closed((folder / LOADED_LOG_FILE_NAME).unlink)
    except OSError:
        pass
    release_lock(folder / LOCK_FOLDER_NAME)


def clear_old_logs(sessions_folder: Path, keep_days: int, now: Optional[float] = None) -> None:
    """Remove each session's loaded log that was last changed more than the given days ago."""
    oldest = (time.time() if now is None else now) - keep_days * SECONDS_PER_DAY
    for folder in session_folders(Path(sessions_folder)):
        path = folder / LOADED_LOG_FILE_NAME
        try:
            if path.is_file() and path.stat().st_mtime < oldest:
                once_closed(path.unlink)
        except OSError:
            pass
