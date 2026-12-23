"""session_start.py: the action at the start of a Claude session. Its arguments name the features it acts for.

It reads the event's JSON on standard input: the folder the session works in (`cwd`) and the session's identifier. For `values`, a valid identifier is exported in the file that `CLAUDE_ENV_FILE` names, so every later command of the session has it, and the session's folder is made in the state folder. For `orientation`, the orientation report is printed into the session, cut to the most that Claude takes from one hook's output, or one line in its place when it cannot be made. It wires nothing and always exits 0.

Usage: engine.py run --wired <wired folder> <module path> session-start <feature>...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from baseline.features.entry.script_session import ScriptSessionError, session_places, session_state_folder
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.files import json_object_of
from lib.forms.handed import text_of
from lib.sessions.values import SESSION_ID_VARIABLE, is_valid_session_id, session_folder

from .session_start_hook import ORIENTATION_FEATURE, VALUES_FEATURE

# CONSTANTS ---------------------------------------------------------------- #

# The variable that Claude sets for this action: a file whose exports every later command of the session has.
ENV_FILE_VARIABLE = "CLAUDE_ENV_FILE"
# The most characters that Claude takes from the output of one hook.
OUTPUT_LIMIT = 10000
# Stated here and not with the report's code, so that a text is marked as cut even when that code cannot be imported.
CUT_NOTICE = "\n[Cut here: this is longer than Claude takes from one hook's output, so the end of the orientation report is missing.]"

CWD_KEY = "cwd"
SESSION_ID_KEY = "session_id"

# HELPERS ---------------------------------------------------------------- #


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


def failure_line(reason: str) -> str:
    """Give the line that stands in for the report when it cannot be made."""
    return f"The orientation report could not be made: {reason}. The session starts without it."


def within_output_limit(text: str) -> str:
    """Give the text, one over the hook's output limit cut to end with the notice, inside the limit."""
    if len(text) <= OUTPUT_LIMIT:
        return text
    return text[: OUTPUT_LIMIT - len(CUT_NOTICE)] + CUT_NOTICE


# CORE - SESSION VALUES ---------------------------------------------------------------- #


def keep_identifier(event: Mapping[str, Any], environ: Mapping[str, str]) -> None:
    """Export the event's session identifier and make the session's folder, or do nothing without a valid one."""
    session_id = event.get(SESSION_ID_KEY)
    if not is_valid_session_id(session_id):
        return
    env_file = environ.get(ENV_FILE_VARIABLE, "")
    if env_file:
        append_export(env_file, session_id)
    make_session_folder(environ, session_id)


# CORE - ORIENTATION REPORT ---------------------------------------------------------------- #


def report_for(event: Mapping[str, Any], environ: Mapping[str, str]) -> str:
    """Give the report for the event and the wired folder of the session's environment, or the line that stands in for it."""
    start_folder = text_of(event, CWD_KEY)
    try:
        session_places(environ)
    except ScriptSessionError as error:
        return failure_line(str(error))
    if not start_folder:
        return failure_line("the event gives no cwd")
    # Imported here, so that a fault in the report's code gives its failure line and leaves the rest of this action.
    from ....orientation import start_report

    session_id = text_of(event, SESSION_ID_KEY) or None
    start = start_report.SessionStart(Path(environ[WIRED_FOLDER_VARIABLE]), start_folder, session_id)
    try:
        return start_report.start_report(start, environ)
    except start_report.ReportError as error:
        return failure_line(str(error))


def print_report(event: Mapping[str, Any], environ: Mapping[str, str]) -> None:
    """Print the report for the event, cut to the hook's output limit, whatever the report's code does."""
    try:
        text = report_for(event, environ)
    except Exception as error:  # the session must start whatever the report's code does
        text = failure_line(f"{type(error).__name__}: {error}")
    print(within_output_limit(text))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Do the work of each feature named, and give 0 whatever happens."""
    features = sys.argv[1:] if argv is None else argv
    environ = os.environ if environ is None else environ
    event = json_object_of(sys.stdin.read() if event_text is None else event_text)
    if VALUES_FEATURE in features:
        keep_identifier(event, environ)
    if ORIENTATION_FEATURE in features:
        print_report(event, environ)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
