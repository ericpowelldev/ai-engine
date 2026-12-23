"""A session's values: the name of the session's identifier variable, and the file `values.json` in the session's folder, changed under the lock folder `values.lock` beside it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable, Dict, Mapping, Optional

from lib.files.files import write_whole
from lib.files.lock_folder import acquire_lock, release_lock
from lib.sessions import folders

# TYPES ---------------------------------------------------------------- #


class DamagedValuesError(ValueError):
    """A values file that is there and cannot be read as one JSON object, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

# The variable of a session that holds its identifier, which a launch clears and the start of a session sets.
SESSION_ID_VARIABLE = "ENGINE_SESSION_ID"

VALUES_FILE_NAME = "values.json"
# The lock folder beside the values file: a writer reads and writes the file only while it holds the lock, so that two writers of one session lose no value.
VALUES_LOCK_NAME = "values.lock"
# How long a writer waits for the lock, and the age after which a lock whose owner cannot be told is broken.
VALUES_LOCK_WAIT_SECONDS = 2
VALUES_STALE_LOCK_SECONDS = 30
VALUE_NAME_PATTERN = re.compile(r"^[a-z0-9_-]+$")

# HELPERS ---------------------------------------------------------------- #


def _values_object(path: Path) -> Dict[str, object]:
    """Read the object of a values file, empty when there is no file, raising DamagedValuesError for one that cannot be read or holds no object."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise DamagedValuesError(f"the values file cannot be read: {path}: {type(error).__name__}: {error}") from error
    if not isinstance(data, dict):
        raise DamagedValuesError(f"the values file holds no JSON object: {path}")
    return data


def _checked_session_id(session_id: str) -> str:
    """Give the identifier, raising ValueError for one that is not safe as a folder name."""
    if not folders.is_valid_session_id(session_id):
        raise ValueError(f"{session_id!r} is not a session identifier")
    return session_id


# CORE - SESSION VALUES ---------------------------------------------------------------- #


def is_valid_value_name(name: object) -> bool:
    """Tell whether a value's name is lower case letters, digits, hyphens, and underscores."""
    return isinstance(name, str) and VALUE_NAME_PATTERN.match(name) is not None


def session_id_of(environ: Mapping[str, str]) -> Optional[str]:
    """Give the session's identifier that an environment holds, or None when it holds none or one that is not valid."""
    session_id = environ.get(SESSION_ID_VARIABLE, "")
    return session_id if folders.is_valid_session_id(session_id) else None


def given_session_id(given: Optional[str], environ: Mapping[str, str]) -> Optional[str]:
    """Give the identifier given with `--session`, else the session's own, or None when there is none. Raises ValueError for one that is not valid."""
    session_id = given or environ.get(SESSION_ID_VARIABLE, "")
    if not session_id:
        return None
    if not folders.is_valid_session_id(session_id):
        raise ValueError(f"{session_id!r} is not a session identifier (letters, digits, hyphens, and underscores)")
    return session_id


def read_values(sessions_folder: Path, session_id: str) -> Dict[str, str]:
    """Read a session's values whose value is text, empty when there is no file, raising ValueError for an invalid identifier and DamagedValuesError for a damaged file."""
    folder = folders.find_session_folder(sessions_folder, _checked_session_id(session_id))
    data = _values_object(folder / VALUES_FILE_NAME) if folder is not None else {}
    return {name: value for name, value in data.items() if isinstance(value, str)}


def set_value(
    sessions_folder: Path,
    session_id: str,
    name: str,
    value: str,
    wait_seconds: float = VALUES_LOCK_WAIT_SECONDS,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Keep one named value of a session, reading and writing the whole file under the values lock. Raises ValueError for an invalid identifier or name, DamagedValuesError for a damaged file, which is left as it is, and OSError when the session's folder cannot be made or the values lock cannot be had in `wait_seconds`. A stale lock is broken."""
    if not is_valid_value_name(name):
        raise ValueError(f"{name!r} is not a value name")
    folder = folders.make_session_folder(sessions_folder, _checked_session_id(session_id), clock=clock, sleep=sleep)
    lock = folder / VALUES_LOCK_NAME
    if not acquire_lock(lock, wait_seconds, VALUES_STALE_LOCK_SECONDS, clock, sleep):
        raise TimeoutError(f"the values of session {session_id} are locked by another writer: {lock}")
    try:
        values = _values_object(folder / VALUES_FILE_NAME)
        values[name] = value
        write_whole(folder / VALUES_FILE_NAME, json.dumps(values, indent=2, sort_keys=True) + "\n")
    finally:
        release_lock(lock)
