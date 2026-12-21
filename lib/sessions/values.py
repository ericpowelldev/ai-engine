"""A session's values: the name of the session's identifier variable, the session's folder in the state folder, and the file `values.json` in it, changed under the lock folder `values.lock` beside it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable, Dict, Mapping, Optional

from lib.files.files import write_whole
from lib.files.lock_folder import acquire_lock, release_lock

# CONSTANTS ---------------------------------------------------------------- #

# The variable of a session that holds its identifier, which a launch clears and the start of a session sets.
SESSION_ID_VARIABLE = "ENGINE_SESSION_ID"

VALUES_FILE_NAME = "values.json"
# The lock folder beside the values file: a writer reads and writes the file only while it holds the lock, so that two writers of one session lose no value.
VALUES_LOCK_NAME = "values.lock"
# How long a writer waits for the lock, and the age after which a lock whose owner cannot be told is broken.
VALUES_LOCK_WAIT_SECONDS = 2
VALUES_STALE_LOCK_SECONDS = 30
SESSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
VALUE_NAME_PATTERN = re.compile(r"^[a-z0-9_-]+$")

# HELPERS ---------------------------------------------------------------- #


def _textual(data: object) -> Dict[str, str]:
    """Keep the entries of a parsed values file whose name and value are text, and nothing for any other shape."""
    if not isinstance(data, dict):
        return {}
    return {name: value for name, value in data.items() if isinstance(name, str) and isinstance(value, str)}


def _required_session_folder(state_folder: Path, session_id: str) -> Path:
    """Give the session's folder, raising ValueError for an identifier that is not safe as a folder name."""
    folder = session_folder(state_folder, session_id)
    if folder is None:
        raise ValueError(f"{session_id!r} is not a session identifier")
    return folder


# CORE - SESSION VALUES ---------------------------------------------------------------- #


def is_valid_session_id(session_id: object) -> bool:
    """Tell whether a session identifier is letters, digits, hyphens, and underscores, so that it is safe as a folder name."""
    return isinstance(session_id, str) and SESSION_ID_PATTERN.match(session_id) is not None


def is_valid_value_name(name: object) -> bool:
    """Tell whether a value's name is lower case letters, digits, hyphens, and underscores."""
    return isinstance(name, str) and VALUE_NAME_PATTERN.match(name) is not None


def session_id_of(environ: Mapping[str, str]) -> Optional[str]:
    """Give the session's identifier that an environment holds, or None when it holds none or one that is not valid."""
    session_id = environ.get(SESSION_ID_VARIABLE, "")
    return session_id if is_valid_session_id(session_id) else None


def given_session_id(given: Optional[str], environ: Mapping[str, str]) -> Optional[str]:
    """Give the identifier given with `--session`, else the session's own, or None when there is none. Raises ValueError for one that is not valid."""
    session_id = given or environ.get(SESSION_ID_VARIABLE, "")
    if not session_id:
        return None
    if not is_valid_session_id(session_id):
        raise ValueError(f"{session_id!r} is not a session identifier (letters, digits, hyphens, and underscores)")
    return session_id


def session_folder(state_folder: Path, session_id: str) -> Optional[Path]:
    """Give the folder of one session in the state folder, or None for an identifier that is not safe as a folder name."""
    if not is_valid_session_id(session_id):
        return None
    return Path(state_folder) / session_id


def read_values(state_folder: Path, session_id: str) -> Dict[str, str]:
    """Read a session's values, empty when the file is missing or unreadable, raising ValueError for an invalid identifier."""
    path = _required_session_folder(state_folder, session_id) / VALUES_FILE_NAME
    try:
        return _textual(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}


def set_value(
    state_folder: Path,
    session_id: str,
    name: str,
    value: str,
    wait_seconds: float = VALUES_LOCK_WAIT_SECONDS,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Keep one named value of a session, reading and writing the whole file under the values lock. Raises ValueError for an invalid identifier or name, and OSError when the folder cannot be made or the lock cannot be had in `wait_seconds`. A stale lock is broken."""
    if not is_valid_value_name(name):
        raise ValueError(f"{name!r} is not a value name")
    folder = _required_session_folder(state_folder, session_id)
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / VALUES_LOCK_NAME
    if not acquire_lock(lock, wait_seconds, VALUES_STALE_LOCK_SECONDS, clock, sleep):
        raise TimeoutError(f"the values of session {session_id} are locked by another writer: {lock}")
    try:
        values = read_values(state_folder, session_id)
        values[name] = value
        write_whole(folder / VALUES_FILE_NAME, json.dumps(values, indent=2, sort_keys=True) + "\n")
    finally:
        release_lock(lock)
