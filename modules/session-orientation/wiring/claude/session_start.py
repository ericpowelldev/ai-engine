"""session_start.py: the action at the start of a Claude session, which prints the orientation report into the session.

It reads the event's JSON on standard input: the folder the session works in (`cwd`) and the session's identifier. Whichever way the session starts, the report shows the issues that the wiring's log holds, and the action wires nothing and writes nothing. The report is cut to the most that Claude takes from one hook's output. It always exits 0, and a report that cannot be made prints one line in its place.

Usage: engine.py run --wired <wired folder> <module path> session-start
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import ScriptSessionError, session_places
from lib.files.python_file import load_python_file
from lib.forms.handed import text_of

# CONSTANTS ---------------------------------------------------------------- #

REPORT_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "report"
# The most characters that Claude takes from the output of one hook.
OUTPUT_LIMIT = 10000

CWD_KEY = "cwd"
SESSION_ID_KEY = "session_id"

# HELPERS ---------------------------------------------------------------- #


def event_of(event_text: str) -> Dict[str, Any]:
    """Give the event's JSON object, or an empty one when the text holds none."""
    try:
        event = json.loads(event_text)
    except ValueError:
        return {}
    return event if isinstance(event, dict) else {}


def failure_line(reason: str) -> str:
    """Give the line that stands in for the report when it cannot be made."""
    return f"The orientation report could not be made: {reason}. The session starts without it."


def start_report_module():
    """Load the neutral report of this module's script folder by its path."""
    return load_python_file(REPORT_FOLDER / "start_report.py", once=True)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def report_for(event: Mapping[str, Any], environ: Mapping[str, str]) -> str:
    """Give the report for the event and the wired folder of the session's environment, or the line that stands in for it."""
    start_folder = text_of(event, CWD_KEY)
    try:
        session_places(environ)
    except ScriptSessionError as error:
        return failure_line(str(error))
    wired_folder = environ[WIRED_FOLDER_VARIABLE]
    if not start_folder:
        return failure_line("the event gives no cwd")
    report = start_report_module()
    session_id = text_of(event, SESSION_ID_KEY) or None
    start = report.SessionStart(Path(wired_folder), start_folder, session_id)
    try:
        return report.start_report(start, environ)
    except report.ReportError as error:
        return failure_line(str(error))


def main(environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Print the report for the event, cut to the hook's output limit, and give 0 whatever happens."""
    environ = os.environ if environ is None else environ
    event = event_of(sys.stdin.read() if event_text is None else event_text)
    try:
        text = report_for(event, environ)
    except Exception as error:  # the session must start whatever the report's code does
        text = failure_line(f"{type(error).__name__}: {error}")
    print(text[:OUTPUT_LIMIT])
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
