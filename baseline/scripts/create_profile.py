"""create_profile.py: create a profile from the template in a folder, add it to the known profiles, wire it for each brand, and write its launchers.
When a profile gets a launcher and the launcher folder is not on the path, it prints the line that the architect adds once on this machine.

Usage: engine.py create-profile --folder <folder> --brand <brand> [<brand>...] --name <name> [--description <text>] [--extends <profile folder>]

It prints each launcher's name and how to start it, and each warning on stderr. It exits 1 with the problems when it creates nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.creating.profile import create_profile
from baseline.file_names import ENGINE_ROOT
from baseline.launching.launchers import path_lines
from baseline.launching.machine import Machine, bin_folder_of, this_machine
from baseline.launching.ready import ReadyProfile
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "create-profile"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `create-profile`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}",description="Create a profile from the template and make it ready to launch.", allow_abbrev=False)
    parser.add_argument("--folder", required=True, help="the folder to create the profile in (missing or empty, and its parent must exist)")
    parser.add_argument("--brand", required=True, nargs="+", action="extend", help="a brand of agent that the profile gets a launcher for (one or more)")
    parser.add_argument("--name", required=True, help="the profile's name: its label, and the second word of each of its launchers, <brand>-<name>")
    parser.add_argument("--description", help="what the profile is for, shown where profiles are listed (by default the template's empty one)")
    parser.add_argument("--extends", help="the folder of a profile that this one builds on")
    return parser.parse_args(argv)


def launcher_lines(ready: ReadyProfile, engine_root: Path, platform: str, path_value: str) -> List[str]:
    """Give one line per launcher with how to start it, then the lines that put the launcher folder on the path when the profile has a launcher and the path lacks the folder."""
    lines = [f"Launcher {name}: start it with `{name}`, in any folder" for name in ready.launchers.values()]
    if lines:
        lines += path_lines(bin_folder_of(engine_root), platform, path_value)
    return lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
) -> int:
    """Create the profile and print its launchers, or print the problems and give 1 when nothing was created."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    try:
        machine = machine or this_machine(environ, platform.system())
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    result = create_profile(
        arguments.folder,
        arguments.brand,
        engine_root=Path(engine_root or ENGINE_ROOT),
        machine=machine,
        environ=environ,
        name=arguments.name,
        description=arguments.description,
        extends=arguments.extends,
    )
    problems = result.problems + ([result.ready.problem] if result.ready is not None and result.ready.problem else [])
    if problems or result.ready is None:
        for problem in problems:
            say(SCRIPT_NAME, problem)
        return FAILURE_EXIT_CODE
    for line in result.ready.lines:
        say(SCRIPT_NAME, line)
    print(f"Created the profile {result.ready.name} in {result.ready.folder}")
    for line in launcher_lines(result.ready, Path(engine_root or ENGINE_ROOT), machine.platform, environ.get("PATH", "")):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
