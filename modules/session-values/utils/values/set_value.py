"""set_value.py: keep one named value of the session and print it as `name: value`.

It exits 2 with a message when the name, the session, or the session's wired folder cannot be used, and 1 when the value cannot be written.

Usage: engine.py run <module path> set <name> <value> [--session <id>]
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
from lib.sessions.values import set_value

session_target_file = load_python_file(Path(__file__).resolve().parent / "session_target.py", once=True)
TargetError = session_target_file.TargetError
require_value_name = session_target_file.require_value_name
session_target = session_target_file.session_target

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "set"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `set`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Keep one named value of the session.")
    parser.add_argument("name", help="the value's name: lower case letters, digits, hyphens, and underscores")
    parser.add_argument("value", help="the value's text")
    parser.add_argument("--session", help="the session's identifier, in place of the session's own")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Keep the value, print it, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        require_value_name(arguments.name)
        state_folder, session_id = session_target(arguments.session, environ)
    except TargetError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    try:
        set_value(state_folder, session_id, arguments.name, arguments.value)
    except OSError as error:
        say(SCRIPT_NAME, f"the value could not be kept: {error}")
        return FAILURE_EXIT_CODE
    print(f"{arguments.name}: {arguments.value}")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
