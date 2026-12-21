"""select_flow.py: keep the flow that the session works in, or that it works with the default behavior, and print the line that names it.

It exits 2 with a message when the arguments, the session, or the session's wired folder cannot be used, and 1 when the flow cannot be written.

Usage: run.sh run <entry name> select <flow>
       run.sh run <entry name> select --default
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.python_file import load_python_file

session_flow = load_python_file(Path(__file__).resolve().parent / "session_flow.py", once=True)
FlowWriteError = session_flow.FlowWriteError
SessionFlowError = session_flow.SessionFlowError
flow_line = session_flow.flow_line
keep_flow = session_flow.keep_flow
validate = load_python_file(Path(__file__).resolve().parent / "validate.py", once=True)
NO_FLOW_NAME = validate.NO_FLOW_NAME

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "select"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `select`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Keep the session's flow.")
    parser.add_argument("flow", nargs="?", default="", help="the name of the flow to keep")
    parser.add_argument("--default", action="store_true", help="keep that the session works with the default behavior")
    return parser.parse_args(list(argv))


def chosen_flow(arguments: argparse.Namespace) -> Optional[str]:
    """Give the value to keep: the flow, or the word for no flow with `--default`, or None when the arguments name both or neither, or name the word for no flow as a flow."""
    if arguments.default == bool(arguments.flow.strip()) or arguments.flow == NO_FLOW_NAME:
        return None
    return NO_FLOW_NAME if arguments.default else arguments.flow


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Keep the flow, print the line that names it, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    flow = chosen_flow(arguments)
    if flow is None:
        say(SCRIPT_NAME, "give the name of one flow, or --default alone")
        return USAGE_EXIT_CODE
    try:
        keep_flow(environ, flow)
    except FlowWriteError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    except SessionFlowError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(flow_line(flow))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
