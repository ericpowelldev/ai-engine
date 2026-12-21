"""The session that the scripts of a session's values work on: the state folder from the places file of the session's wired folder, the session's identifier, and the check of a value's name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.sessions.values import SESSION_ID_VARIABLE, is_valid_session_id, is_valid_value_name

# TYPES ---------------------------------------------------------------- #


class TargetError(Exception):
    """The session or the value that a script names cannot be used, with the reason as its message."""


# CORE - SESSION TARGET ---------------------------------------------------------------- #


def state_folder_of(environ: Mapping[str, str]) -> Path:
    """Give the state folder that the places file of the session's wired folder names, raising TargetError when there is no wired folder or no usable places file."""
    try:
        return session_state_folder(environ)
    except ScriptSessionError as error:
        raise TargetError(str(error)) from error


def session_id_from(given: Optional[str], environ: Mapping[str, str]) -> str:
    """Give the session's identifier given with `--session`, else the session's own, raising TargetError when there is none or it is not valid."""
    session_id = given or environ.get(SESSION_ID_VARIABLE, "")
    if not session_id:
        raise TargetError(f"no session: give --session, or run the script in a session, where {SESSION_ID_VARIABLE} is set")
    if not is_valid_session_id(session_id):
        raise TargetError(f"{session_id!r} is not a session identifier (letters, digits, hyphens, and underscores)")
    return session_id


def require_value_name(name: str) -> None:
    """Raise TargetError when a value's name is not valid."""
    if not is_valid_value_name(name):
        raise TargetError(f"{name!r} is not a value name (lower case letters, digits, hyphens, and underscores)")


def session_target(given_session: Optional[str], environ: Mapping[str, str]) -> Tuple[Path, str]:
    """Give the state folder and the identifier of the session that the arguments and the environment name."""
    return state_folder_of(environ), session_id_from(given_session, environ)
