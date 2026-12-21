"""session_start.py: the action at the start of a Claude session, which gives the session's identifier to every later command of the session and makes the session's folder.

It reads the event's JSON on standard input. When that holds a valid `session_id`, it appends the export of the session's identifier variable to the file that `CLAUDE_ENV_FILE` names, and makes the session's folder in the state folder of the session's wired folder, leaving an existing one as it is. It prints nothing and always exits 0, so the session never sees it.

Usage: engine.py run --wired <wired folder> <module path> session-start
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path
from typing import Mapping, Optional

from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.sessions.values import SESSION_ID_VARIABLE, is_valid_session_id, session_folder

# CONSTANTS ---------------------------------------------------------------- #

# The variable that Claude sets for this action: a file whose exports every later command of the session has.
ENV_FILE_VARIABLE = "CLAUDE_ENV_FILE"
SESSION_ID_KEY = "session_id"

# HELPERS ---------------------------------------------------------------- #


def session_id_in(event_text: str) -> Optional[str]:
    """Give the valid session identifier of the event's JSON, or None when the text is no JSON object or holds no valid one."""
    try:
        event = json.loads(event_text)
    except ValueError:
        return None
    session_id = event.get(SESSION_ID_KEY) if isinstance(event, dict) else None
    return session_id if is_valid_session_id(session_id) else None


def export_line(session_id: str) -> str:
    """Give the shell line that exports the session's identifier."""
    return f"export {SESSION_ID_VARIABLE}={shlex.quote(session_id)}\n"


def append_export(env_file: str, session_id: str) -> None:
    """Append the export of the session's identifier to the file of the session's exports, leaving a file that cannot be written as it is."""
    try:
        with open(env_file, "a", encoding="utf-8") as stream:
            stream.write(export_line(session_id))
    except OSError:
        pass


def make_session_folder(environ: Mapping[str, str], session_id: str) -> None:
    """Make the session's folder in the state folder of the session's wired folder, leaving an existing one, or one that cannot be made, as it is."""
    try:
        folder = session_folder(session_state_folder(environ), session_id)
    except ScriptSessionError:
        return
    if folder is None:
        return
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Read the event, export the session's identifier, make the session's folder, and give 0 whatever happens."""
    environ = os.environ if environ is None else environ
    session_id = session_id_in(sys.stdin.read() if event_text is None else event_text)
    if session_id is None:
        return 0
    env_file = environ.get(ENV_FILE_VARIABLE, "")
    if env_file:
        append_export(env_file, session_id)
    make_session_folder(environ, session_id)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
