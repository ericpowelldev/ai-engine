"""session_start.py: the action at the start of a Claude session. Its arguments name the features it acts for.

It reads the event's JSON on standard input: the folder the session works in (`cwd`) and the session's identifier. For `values`, a valid identifier is exported in the file that `CLAUDE_ENV_FILE` names, so every later command of the session has it, and the session's folder is made in the sessions folder, where the event's `cwd` and `transcript_path` are kept as the session's origin. For `cleanup`, the unused session folders are removed, with the days that the argument `--unused-days=<days>` gives. For `orientation`, the orientation report is printed into the session, cut to the most that Claude takes from one hook's output, or one line in its place when it cannot be made. It wires nothing and always exits 0.

Usage: engine.py run --wired <wired folder> <module path> session-start <feature>... [--unused-days=<days>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from baseline.features.entry.script_session import ScriptSessionError, script_sessions_folder, session_places
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.files import json_object_of
from lib.forms.handed import text_of
from lib.sessions.folders import is_valid_session_id, make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE

from ...session_origin import SessionOrigin, read_origin, write_origin
from .session_start_hook import CLEANUP_FEATURE, ORIENTATION_FEATURE, UNUSED_DAYS_ARGUMENT, VALUES_FEATURE

# CONSTANTS ---------------------------------------------------------------- #

# The variable that Claude sets for this action: a file whose exports every later command of the session has.
ENV_FILE_VARIABLE = "CLAUDE_ENV_FILE"
# The most characters that Claude takes from the output of one hook.
OUTPUT_LIMIT = 10000
# Stated here and not with the report's code, so that a text is marked as cut even when that code cannot be imported.
CUT_NOTICE = "\n[Cut here: this is longer than Claude takes from one hook's output, so the end of the orientation report is missing.]"

CWD_KEY = "cwd"
SESSION_ID_KEY = "session_id"
TRANSCRIPT_PATH_KEY = "transcript_path"

# HELPERS ---------------------------------------------------------------- #


def export_line(session_id: str) -> str:
    """Give the shell line that exports the session's identifier."""
    return f"export {SESSION_ID_VARIABLE}={shlex.quote(session_id)}\n"


def append_export(env_file: str, session_id: str) -> None:
    """Append the export of the session's identifier to the file of the session's exports, leaving a file that cannot be written as it is."""
    try:
        with open(env_file, "a", encoding="utf-8", newline="\n") as stream:
            stream.write(export_line(session_id))
    except OSError:
        pass


def keep_session_folder(environ: Mapping[str, str], session_id: str) -> Optional[Path]:
    """Give the session's folder in the sessions folder of the session's wired folder, made when missing, or None when it cannot be made."""
    try:
        return make_session_folder(script_sessions_folder(environ), session_id)
    except (ScriptSessionError, OSError):
        return None


def keep_origin(session_folder: Path, event: Mapping[str, Any]) -> None:
    """Keep the folder of the session's first start and the event's transcript path as the session's origin, or do nothing when there is no folder or the file cannot be written."""
    kept = read_origin(session_folder)
    # The event's folder moves with the session, so a later start must not replace the first one.
    folder = kept.folder if kept is not None else text_of(event, CWD_KEY)
    if not folder:
        return
    try:
        write_origin(session_folder, SessionOrigin(folder, text_of(event, TRANSCRIPT_PATH_KEY) or (kept.transcript_path if kept is not None else "")))
    except (OSError, ValueError):
        pass


def unused_days_of(arguments: Sequence[str]) -> Optional[int]:
    """Give the days of the cleanup from the script's arguments, or None when none gives a whole number above zero."""
    given = next((argument[len(UNUSED_DAYS_ARGUMENT) :] for argument in arguments if argument.startswith(UNUSED_DAYS_ARGUMENT)), "")
    return int(given) if given.isdecimal() and int(given) > 0 else None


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
    """Export the event's session identifier, make the session's folder, and keep the session's origin there, or do nothing without a valid identifier."""
    session_id = event.get(SESSION_ID_KEY)
    if not is_valid_session_id(session_id):
        return
    env_file = environ.get(ENV_FILE_VARIABLE, "")
    if env_file:
        append_export(env_file, session_id)
    session_folder = keep_session_folder(environ, session_id)
    if session_folder is not None:
        keep_origin(session_folder, event)


# CORE - CLEANUP ---------------------------------------------------------------- #


def clean_up(event: Mapping[str, Any], environ: Mapping[str, str], unused_days: Optional[int]) -> None:
    """Run the cleanup for the event's session, doing nothing more on any problem of it."""
    if unused_days is None:
        return
    try:
        # Imported here, so that a fault in the cleanup's code leaves the rest of this action.
        from ....cleanup import cleanup

        cleanup.clean_session_folders(script_sessions_folder(environ), text_of(event, SESSION_ID_KEY), unused_days)
    except Exception:  # the session must start whatever the cleanup does
        pass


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
    """Do the work of each feature that the arguments name, in the order of the hook's features, and give 0 whatever happens."""
    arguments = sys.argv[1:] if argv is None else argv
    environ = os.environ if environ is None else environ
    event = json_object_of(sys.stdin.read() if event_text is None else event_text)
    if VALUES_FEATURE in arguments:
        keep_identifier(event, environ)
    if CLEANUP_FEATURE in arguments:
        clean_up(event, environ, unused_days_of(arguments))
    if ORIENTATION_FEATURE in arguments:
        print_report(event, environ)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
