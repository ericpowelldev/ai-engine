"""The folder of the checks in a session's folder, where the pauses of the session and its long messages are."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from lib.sessions.folders import make_session_folder

# CONSTANTS ---------------------------------------------------------------- #

CHECKS_SUBFOLDER = "checks"

# CORE - SESSION FILES ---------------------------------------------------------------- #


def checks_folder(sessions_folder: str, session_id: str) -> Optional[Path]:
    """Give the path of the checks' folder in the session's folder, which is made when there is none, or None when the session has no usable identifier or its folder cannot be had."""
    if not sessions_folder:
        return None
    try:
        session = make_session_folder(Path(sessions_folder), session_id)
    except OSError:
        return None
    return None if session is None else session / CHECKS_SUBFOLDER
