"""create_module.py: create a module from the template in a folder, and optionally add it to the load order of a profile.

Usage: run.sh create-module --folder <folder> [--name <name>] [--profile <profile folder>]

It prints what it created and, when a profile is named, the entry it added to that profile's load order. It exits 1 with the problem when it creates nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
from typing import Optional, Sequence

from baseline.creating.module import create_module
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "create-module"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `create-module`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME,description="Create a module from the template.")
    parser.add_argument("--folder", required=True, help="the folder to create the module in (its parent must exist)")
    parser.add_argument("--name", help="the module's name (by default the folder's name)")
    parser.add_argument("--profile", help="a profile folder whose load order gets an entry for the module")
    return parser.parse_args(argv)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Create the module and print the result, exiting 1 with the problems when nothing was created."""
    args = parse_arguments(argv)
    result = create_module(args.folder, args.name, args.profile)
    if result.problems:
        for problem in result.problems:
            say(SCRIPT_NAME, problem)
        raise SystemExit(FAILURE_EXIT_CODE)
    print(f"Created the module in {os.path.abspath(args.folder)}")
    if result.entry is not None:
        print(f"Added to the load order of {os.path.abspath(args.profile)}: name {result.entry['name']}, path {result.entry['path']}")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
