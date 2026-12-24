"""select_flow.py: keep the flow that the session works in, and print the line that names it.

It exits 2 with a message when the arguments, the session, or the session's wired folder cannot be used, or no flow has the name, and 1 when the flow cannot be written.

Usage: engine.py run <module path> select <flow>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.sessions.flow import DEFAULT_FLOW

from ..session_flow import FlowWriteError, SessionFlowError, flow_line, keep_flow

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "select"
MISSING_FLOW_MESSAGE = f"give the name of one flow, or {DEFAULT_FLOW} for no special flow"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `select`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Keep the session's flow.")
    parser.add_argument("flow", nargs="?", default="", help=f"the name of the flow to keep, or {DEFAULT_FLOW} for no special flow")
    return parser.parse_args(list(argv))


def chosen_flow(arguments: argparse.Namespace) -> Optional[str]:
    """Give the flow to keep, as given, or None when the argument is blank or missing."""
    return arguments.flow if arguments.flow.strip() else None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Keep the flow, print the line that names it, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    flow = chosen_flow(arguments)
    if flow is None:
        say(SCRIPT_NAME, MISSING_FLOW_MESSAGE)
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
