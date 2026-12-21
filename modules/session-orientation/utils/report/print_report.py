"""print_report.py: wire the session's profile again and print the orientation report, for a session that orients again on demand.

The session's wired folder comes from `ENGINE_WIRED_FOLDER`, and the session's identifier from `ENGINE_SESSION_ID` when it is set. The folder the session works in is the argument, else the current folder. It exits 2 with a message when the session has no wired folder, and 1 when the report cannot be made.

Usage: run.sh run <entry name> report [<folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.python_file import load_python_file
from lib.sessions.values import session_id_of

start_report_file = load_python_file(Path(__file__).resolve().parent / "start_report.py", once=True)
ReportError = start_report_file.ReportError
SessionStart = start_report_file.SessionStart
start_report = start_report_file.start_report

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "report"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `report`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Wire the session's profile again and print the orientation report.")
    parser.add_argument("folder", nargs="?", default="", help="the folder the session works in, else the current folder")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the report of the session after wiring it again, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    wired_folder = environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        say(SCRIPT_NAME, f"{WIRED_FOLDER_VARIABLE} is not set, so the engine did not start this session")
        return USAGE_EXIT_CODE
    start = SessionStart(Path(wired_folder), os.path.abspath(arguments.folder or os.getcwd()), session_id_of(environ), wire_again=True)
    try:
        print(start_report(start, environ))
    except ReportError as error:
        say(SCRIPT_NAME, f"the orientation report could not be made: {error}")
        return FAILURE_EXIT_CODE
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
