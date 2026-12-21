"""current_flow.py: print the line that names the session's flow, the part of the orientation report run at the start of a session, or with `--name` only the flow's name, the part of the status line.

A session that has selected no flow gets the project's default flow, marked as the default in the line, when the module's option `default_flow` names one. A flow that the session selected wins, and so does the choice of the default behavior. Without the session's identifier or wired folder, the session has no flow kept. With `--name`, it prints nothing when no flow is selected or the default behavior was chosen. It exits 2 with a message when the places file of the session's wired folder cannot be used. The folder the session started in may follow as the last argument, and is not read.

Usage: run.sh run <entry name> current [--name] [<folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.files.python_file import load_python_file

session_flow = load_python_file(Path(__file__).resolve().parent / "session_flow.py", once=True)
SessionFlowError = session_flow.SessionFlowError
effective_flow = session_flow.effective_flow
flow_line = session_flow.flow_line
flow_name = session_flow.flow_name

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "current"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `current`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the line that names the session's flow.")
    parser.add_argument("--name", action="store_true", help="print only the flow's name, or nothing when no flow is selected")
    parser.add_argument("folder", nargs="?", default="", help="the folder the session started in, not read")
    return parser.parse_args(list(argv))


def flow_output(flow: str, is_default_flow: bool, name_only: bool) -> str:
    """Give the output of `current`: the line of the session's flow, or only the flow's name with its line end, empty when there is no name."""
    if not name_only:
        return flow_line(flow, is_default_flow) + "\n"
    name = flow_name(flow)
    return name + "\n" if name else ""


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the line or the name of the session's flow, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        flow, is_default_flow = effective_flow(environ)
    except SessionFlowError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(flow_output(flow, is_default_flow, arguments.name), end="")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
