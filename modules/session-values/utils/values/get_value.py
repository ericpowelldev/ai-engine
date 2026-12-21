"""get_value.py: print one named value of the session, or every value as `name: value` lines.

An unknown name prints nothing. It exits 2 with a message when the name, the session, or the session's wired folder cannot be used.

Usage: engine.py run <module path> get [<name>] [--session <id>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.files.python_file import load_python_file
from lib.sessions.values import read_values

session_target_file = load_python_file(Path(__file__).resolve().parent / "session_target.py", once=True)
TargetError = session_target_file.TargetError
require_value_name = session_target_file.require_value_name
session_target = session_target_file.session_target

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "get"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `get`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print one named value of the session, or every value.")
    parser.add_argument("name", nargs="?", help="the value's name (by default every value prints as `name: value` lines)")
    parser.add_argument("--session", help="the session's identifier, in place of the session's own")
    return parser.parse_args(list(argv))


def value_lines(values: Mapping[str, str], name: Optional[str]) -> List[str]:
    """Give the lines to print: the named value alone, nothing for an unknown name, or every value as `name: value` in name order."""
    if name is not None:
        return [values[name]] if name in values else []
    return [f"{key}: {values[key]}" for key in sorted(values)]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the value, or every value, and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        if arguments.name is not None:
            require_value_name(arguments.name)
        state_folder, session_id = session_target(arguments.session, environ)
    except TargetError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    for line in value_lines(read_values(state_folder, session_id), arguments.name):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
