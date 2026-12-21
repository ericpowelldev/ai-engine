"""The session that the scripts of a session's values work on: the state folder from the places file of the session's wired folder, the session's identifier, and the check of a value's name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.sessions.values import SESSION_ID_VARIABLE, given_session_id, is_valid_value_name

# TYPES ---------------------------------------------------------------- #


class TargetError(Exception):
    """The session or the value that a script names cannot be used, with the reason as its message."""


# CORE - SESSION TARGET ---------------------------------------------------------------- #


def require_value_name(name: str) -> None:
    """Raise TargetError when a value's name is not valid."""
    if not is_valid_value_name(name):
        raise TargetError(f"{name!r} is not a value name (lower case letters, digits, hyphens, and underscores)")


def session_target(given_session: Optional[str], environ: Mapping[str, str]) -> Tuple[Path, str]:
    """Give the state folder and the identifier of the session that the arguments and the environment name, raising TargetError when either cannot be used."""
    try:
        session_id = given_session_id(given_session, environ)
        state_folder = session_state_folder(environ)
    except (ScriptSessionError, ValueError) as error:
        raise TargetError(str(error)) from error
    if session_id is None:
        raise TargetError(f"no session: give --session, or run the script in a session, where {SESSION_ID_VARIABLE} is set")
    return state_folder, session_id
