"""The folders of sessions: each is named `<unix start>-<session id>` in one parent folder, found by the identifier, and made once under a lock folder beside it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Callable, List, Optional

from lib.files.lock_folder import acquire_lock, release_lock
from lib.names.system_paths import is_link

# CONSTANTS ---------------------------------------------------------------- #

SESSION_ID_FORM = r"[A-Za-z0-9_-]+"
# The name of a session's folder: the time the session started, in seconds, a hyphen, and the session's identifier.
SESSION_FOLDER_PATTERN = re.compile(rf"([0-9]+)-({SESSION_ID_FORM})")
# The lock folder of one session's folder. Its leading dot keeps it from reading as a session's folder.
SESSION_FOLDER_LOCK_NAME = ".{session_id}.lock"
# How long a maker waits for the lock, and the age after which a lock whose owner cannot be told is broken.
SESSION_FOLDER_LOCK_WAIT_SECONDS = 2
SESSION_FOLDER_STALE_LOCK_SECONDS = 30

# HELPERS ---------------------------------------------------------------- #


def _folders_of_form(parent: Path) -> List[Path]:
    """List the folders in a parent whose name has the form of a session's folder, earliest start first and no link among them, raising OSError for a parent that is there and cannot be listed."""
    try:
        with os.scandir(parent) as entries:
            names = [entry.name for entry in entries if SESSION_FOLDER_PATTERN.fullmatch(entry.name) and entry.is_dir() and not is_link(entry.path)]
    except (FileNotFoundError, NotADirectoryError):
        return []
    return [Path(parent) / name for name in sorted(names, key=lambda name: (int(SESSION_FOLDER_PATTERN.fullmatch(name).group(1)), name))]


def _folder_of(parent: Path, session_id: str) -> Optional[Path]:
    """Give the earliest folder of a session in a parent, or None, raising OSError for a parent that is there and cannot be listed."""
    return next((folder for folder in _folders_of_form(parent) if SESSION_FOLDER_PATTERN.fullmatch(folder.name).group(2) == session_id), None)


# CORE - SESSION FOLDERS ---------------------------------------------------------------- #


def is_valid_session_id(session_id: object) -> bool:
    """Tell whether a session identifier is letters, digits, hyphens, and underscores, so that it is safe as a folder name."""
    return isinstance(session_id, str) and re.fullmatch(SESSION_ID_FORM, session_id) is not None


def started_of(folder: Path) -> Optional[int]:
    """Give the start time in the name of a session's folder, or None for a name of another form."""
    found = SESSION_FOLDER_PATTERN.fullmatch(Path(folder).name)
    return int(found.group(1)) if found else None


def session_folders(parent: Path) -> List[Path]:
    """List the session folders in a parent, earliest start first, empty when the parent cannot be listed."""
    try:
        return _folders_of_form(parent)
    except OSError:
        return []


def find_session_folder(parent: Path, session_id: str) -> Optional[Path]:
    """Give the folder of a session in a parent, the one with the earliest start of several, or None when there is none. It makes nothing."""
    if not is_valid_session_id(session_id):
        return None
    try:
        return _folder_of(parent, session_id)
    except OSError:
        return None


def make_session_folder(
    parent: Path,
    session_id: str,
    started: Optional[float] = None,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
) -> Optional[Path]:
    """Give the folder of a session in a parent, made with the start time given, else now, when there is none, or None for an identifier that is not valid. Raises OSError when the folder or its lock cannot be had. A stale lock is broken."""
    if not is_valid_session_id(session_id):
        return None
    parent = Path(parent)
    found = _folder_of(parent, session_id)
    if found is not None:
        return found
    parent.mkdir(parents=True, exist_ok=True)
    lock = parent / SESSION_FOLDER_LOCK_NAME.format(session_id=session_id)
    if not acquire_lock(lock, SESSION_FOLDER_LOCK_WAIT_SECONDS, SESSION_FOLDER_STALE_LOCK_SECONDS, clock, sleep):
        raise TimeoutError(f"the folder of session {session_id} is locked by another maker: {lock}")
    try:
        found = _folder_of(parent, session_id)
        if found is None:
            found = parent / f"{int(clock() if started is None else started)}-{session_id}"
            found.mkdir()
        return found
    finally:
        release_lock(lock)
