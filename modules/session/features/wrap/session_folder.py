"""The session folder that the wrap's scripts work on."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from lib.sessions.values import session_folder

# TYPES ---------------------------------------------------------------- #


class SessionError(Exception):
    """The session that a script names cannot be used, with the reason as its message."""


# CONSTANTS ---------------------------------------------------------------- #

# The exit code of a wrap's script when the session cannot be used.
NO_SESSION_EXIT_CODE = 2

# CORE - WRAP SESSION ---------------------------------------------------------------- #


def existing_session_folder(state_folder: Path, session_id: str) -> Path:
    """Give the session's folder in the state folder. Raises SessionError when it does not exist."""
    folder = session_folder(state_folder, session_id)
    if folder is None or not folder.is_dir():
        raise SessionError(f"the state folder {state_folder} has no folder of the session {session_id}")
    return folder
