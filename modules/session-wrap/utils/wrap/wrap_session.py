"""The session that the wrap's scripts work on: the state folder from the places file of the session's wired folder, the session's identifier, and the session's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional

from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.sessions.values import SESSION_ID_VARIABLE, is_valid_session_id, session_folder

# TYPES ---------------------------------------------------------------- #


class SessionError(Exception):
    """The session that a script names cannot be used, with the reason as its message."""


# CORE - WRAP SESSION ---------------------------------------------------------------- #


def given_session_id(given: Optional[str], environ: Mapping[str, str]) -> Optional[str]:
    """Give the identifier given with `--session`, else the session's own, or None when there is none. Raises SessionError for one that is not valid."""
    session_id = given or environ.get(SESSION_ID_VARIABLE, "")
    if not session_id:
        return None
    if not is_valid_session_id(session_id):
        raise SessionError(f"{session_id!r} is not a session identifier (letters, digits, hyphens, and underscores)")
    return session_id


def state_folder_of(environ: Mapping[str, str]) -> Path:
    """Give the state folder that the places file of the session's wired folder names. Raises SessionError when there is no wired folder or no usable places file."""
    try:
        return session_state_folder(environ)
    except ScriptSessionError as error:
        raise SessionError(str(error)) from error


def existing_session_folder(state_folder: Path, session_id: str) -> Path:
    """Give the session's folder in the state folder. Raises SessionError when it does not exist."""
    folder = session_folder(state_folder, session_id)
    if folder is None or not folder.is_dir():
        raise SessionError(f"the state folder {state_folder} has no folder of the session {session_id}")
    return folder
