"""create_module.py: create a module from the template in a folder, and optionally name it in a profile, last in its load order.

Usage: engine.py create-module --folder <folder> --name <name> [--profile <profile folder>]

It prints what it created and, when a profile is named, the short name it added to that profile. It exits 1 with the problem when it creates nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from typing import Mapping, Optional, Sequence

from baseline.features.creating.module import create_module
from baseline.features.launching.machine import home_folder_of, machine_platform
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.file_names import MODULE_FILE_NAME, PROFILE_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "create-module"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `create-module`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Create a module from the template.", allow_abbrev=False)
    parser.add_argument("--folder", required=True, help="the folder to create the module in (its parent must exist)")
    parser.add_argument("--name", required=True, help=f"the module's label, written as name in its {MODULE_FILE_NAME}")
    parser.add_argument("--profile", help=f"a profile folder whose {PROFILE_FILE_NAME} names the module, last in its load order")
    return parser.parse_args(argv)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Create the module and print the result, returning 1 with the problems when nothing was created or the home folder is not known."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        say(SCRIPT_NAME, "the home folder is not known")
        return FAILURE_EXIT_CODE
    result = create_module(arguments.folder, arguments.name, arguments.profile, home_folder=home_folder, environ=environ)
    if result.problems:
        for problem in result.problems:
            say(SCRIPT_NAME, problem)
        return FAILURE_EXIT_CODE
    print(f"Created the module in {os.path.abspath(arguments.folder)}")
    if result.short_name:
        print(f"Added to the profile {os.path.abspath(arguments.profile)}: {result.short_name}")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
