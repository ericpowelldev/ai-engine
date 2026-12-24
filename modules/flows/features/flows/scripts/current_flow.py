"""current_flow.py: print the line that names the session's flow, the part of the orientation report run at the start of a session, or with `--status-line` the flow's group of the status line, in its colors.

A session that has selected nothing gets the flow that the module's option `starting_flow` names. The line marks it as the starting flow, but names the default flow alone. What the session selected wins. Without the session's identifier or wired folder, the session has nothing selected. It exits 2 with a message when the places file of the session's wired folder cannot be used.

Usage: engine.py run <module path> current [--status-line]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say

from ..session_flow import SessionFlowError, effective_flow, flow_line

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "current"

GRAY = "\033[1;90m"
PINK = "\033[1;38;5;212m"
STATUS_LINE_LABEL = "Flow"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `current`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the line that names the session's flow.")
    parser.add_argument("--status-line", action="store_true", help="print the flow's group of the status line")
    return parser.parse_args(list(argv))


def status_line_group(flow: str) -> str:
    """Give the flow's group of the status line: its name, first letter capitalized, in pink, then the label in gray."""
    return f"{PINK}{flow[:1].upper() + flow[1:]}{GRAY} ({STATUS_LINE_LABEL})"


def flow_output(flow: str, is_starting_flow: bool, for_status_line: bool) -> str:
    """Give the output of `current`: the line of the session's flow, or its group of the status line, with its line end."""
    return (status_line_group(flow) if for_status_line else flow_line(flow, is_starting_flow)) + "\n"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the line or the status line group of the session's flow, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        flow, is_starting_flow = effective_flow(environ)
    except SessionFlowError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(flow_output(flow, is_starting_flow, arguments.status_line), end="")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
