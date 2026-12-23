"""The session that a script of the module works on: the sessions folder from the places file of the session's wired folder, and the session's identifier."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.features.entry.script_session import ScriptSessionError, script_sessions_folder
from lib.sessions.values import SESSION_ID_VARIABLE, given_session_id

# TYPES ---------------------------------------------------------------- #


class TargetError(Exception):
    """The session or the value that a script names cannot be used, with the reason as its message."""


# CORE - SESSION TARGET ---------------------------------------------------------------- #


def session_target(given_session: Optional[str], environ: Mapping[str, str]) -> Tuple[Path, str]:
    """Give the sessions folder and the identifier of the session that the arguments and the environment name, raising TargetError when either cannot be used."""
    try:
        session_id = given_session_id(given_session, environ)
        sessions_folder = script_sessions_folder(environ)
    except (ScriptSessionError, ValueError) as error:
        raise TargetError(str(error)) from error
    if session_id is None:
        raise TargetError(f"no session's identifier is known: give --session, or run the script in a session, where {SESSION_ID_VARIABLE} is set")
    return sessions_folder, session_id
