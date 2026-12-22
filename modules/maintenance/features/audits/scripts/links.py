"""links.py: print each place in the loaded modules that names a piece of content, as `<name>: <module key>: <file>:<line>: <form>`.

The forms are `skill` (a `{{SKILL:<name>}}`) and `include` (an `{{INCLUDE:<file>#<heading>}}`, found by its file or by its file with the heading). Exit 0, and 2 when the session cannot be read.

Usage: engine.py run <module path> links <name>...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say

from ..content_links import find_links
from ..session import read_session

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "links"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List every place that names a piece of content.")
    parser.add_argument("names", nargs="+", help="a name of a piece of content")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print each place that names one of the names."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    session, problem = read_session(os.environ if environ is None else environ)
    if session is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    for line in find_links(session.module_folders, arguments.names):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
