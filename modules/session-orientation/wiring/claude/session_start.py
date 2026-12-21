"""session_start.py: the action at the start of a Claude session, which prints the orientation report into the session.

It reads the event's JSON on standard input: the folder the session works in (`cwd`), the session's identifier, and how the session starts (`source`). When a launcher started the session (its `ENGINE_LAUNCHED_WIRED_FOLDER` is the wired folder given) and the session starts or resumes, the launcher wired the profile a moment before, so the report shows the issues that the wiring's log holds. Otherwise, as when the session is cleared or compacted, or no launcher started it, the profile is wired again first and the report shows that run's issues. The report is cut to the most that Claude takes from one hook's output. It always exits 0, and a report that cannot be made prints one line in its place.

Usage: run.sh run --wired <wired folder> <entry name> session-start <wired folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

from baseline.launching.variables import LAUNCHED_WIRED_FOLDER_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

REPORT_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "report"
START_REPORT_MODULE = "start_report"

# The most characters that Claude takes from the output of one hook.
OUTPUT_LIMIT = 10000

CWD_KEY = "cwd"
SESSION_ID_KEY = "session_id"
SOURCE_KEY = "source"

# The ways a session starts right after a launcher wired its profile.
LAUNCHED_SOURCES = ("startup", "resume")

# HELPERS ---------------------------------------------------------------- #


def event_of(event_text: str) -> Dict[str, Any]:
    """Give the event's JSON object, or an empty one when the text holds none."""
    try:
        event = json.loads(event_text)
    except ValueError:
        return {}
    return event if isinstance(event, dict) else {}


def event_text_field(event: Mapping[str, Any], key: str) -> str:
    """Give a text field of the event, or an empty text."""
    value = event.get(key)
    return value if isinstance(value, str) else ""


def is_same_folder(first: str, second: str) -> bool:
    """Tell whether two paths name one folder once every link is followed. An empty path names none."""
    return bool(first) and bool(second) and os.path.realpath(first) == os.path.realpath(second)


def wires_again(source: str, wired_folder: str, environ: Mapping[str, str]) -> bool:
    """Tell whether the profile is wired again first: always, except when a launcher started this session on this wired folder and the session starts or resumes."""
    launched = is_same_folder(environ.get(LAUNCHED_WIRED_FOLDER_VARIABLE, ""), wired_folder)
    return not (launched and source in LAUNCHED_SOURCES)


def failure_line(reason: str) -> str:
    """Give the line that stands in for the report when it cannot be made."""
    return f"The orientation report could not be made: {reason}. The session starts without it."


def start_report_module():
    """Import the neutral report of this module's script folder, which the script folder's own files import by name."""
    if str(REPORT_FOLDER) not in sys.path:
        sys.path.insert(0, str(REPORT_FOLDER))
    return importlib.import_module(START_REPORT_MODULE)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def report_for(event: Mapping[str, Any], wired_folder: str, environ: Mapping[str, str]) -> str:
    """Give the report for the event, or the line that stands in for it."""
    start_folder = event_text_field(event, CWD_KEY)
    if not wired_folder:
        return failure_line("the hook names no wired folder")
    if not start_folder:
        return failure_line("the event gives no cwd")
    report = start_report_module()
    session_id = event_text_field(event, SESSION_ID_KEY) or None
    start = report.SessionStart(Path(wired_folder), start_folder, session_id, wires_again(event_text_field(event, SOURCE_KEY), wired_folder, environ))
    try:
        return report.start_report(start, environ)
    except report.ReportError as error:
        return failure_line(str(error))


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Print the report for the event, cut to the hook's output limit, and give 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    event = event_of(sys.stdin.read() if event_text is None else event_text)
    try:
        text = report_for(event, arguments[0] if arguments else "", environ)
    except Exception as error:  # the session must start whatever the report's code does
        text = failure_line(f"{type(error).__name__}: {error}")
    print(text[:OUTPUT_LIMIT])
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
