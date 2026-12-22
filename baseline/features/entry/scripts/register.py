"""register.py: add every profile under a folder to the known profiles, and wire each for the brand of each agent module it loads and write its launchers.
When a profile gets a launcher and the launcher folder is not on the path, it prints the line that the architect adds once on this machine.

Before a profile is wired, each env that its values or its loaded modules name and that no file of its chain states is added to its `.local/env.json` with no value. Each env that is not set on this machine is printed with its description.

A profile is a folder with a `profile.json`: the folder itself, a project's `.profile/` folder, or any folder below, never inside a `.local/` folder. A project's `.profile/`, and a profile that loads no agent module, is only added.

Usage: engine.py register <folder>

It prints one line per profile with a line for each env that is not set, and each warning on stderr. It exits 1 when the folder is missing or holds no profile.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT, LOCAL_FOLDER_NAME, PROFILE_FILE_NAME
from baseline.features.creating.env_entries import EnvEntries, add_env_entries
from baseline.features.launching.launchers import path_lines
from baseline.features.launching.machine import Machine, bin_folder_of, this_machine
from baseline.features.launching.ready import ReadyProfile, ready_profile
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "register"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `register`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}",description="Add every profile under a folder to the known profiles and make each ready to launch.", allow_abbrev=False)
    parser.add_argument("folder", help="the folder to look for profiles in, itself included")
    return parser.parse_args(argv)


def find_profile_folders(folder: str) -> List[str]:
    """List each folder under a folder, itself included, that holds a `profile.json`, in sorted order. A `.local/` folder is never entered, and links to folders are not followed."""
    found: List[str] = []
    for current, folders, files in os.walk(os.path.abspath(folder)):
        folders[:] = sorted(name for name in folders if name != LOCAL_FOLDER_NAME)
        if PROFILE_FILE_NAME in files:
            found.append(current)
    return found


def profile_line(ready: ReadyProfile) -> str:
    """Give the one line of a profile: skipped with its problem, only added, or added with the brands wired and the launchers."""
    if ready.problem:
        return f"{ready.folder}: skipped: {ready.problem}"
    line = f"{ready.name} ({ready.folder}): known"
    if ready.wired_brands:
        line += f", wired for {', '.join(ready.wired_brands)}"
    if ready.launchers:
        line += f", launchers {', '.join(ready.launchers.values())}"
    return line


def env_lines(entries: EnvEntries) -> List[str]:
    """Give a line for each env of a profile that is not set, with its description, and the line that says what to do with them, or nothing when every env is set."""
    if not entries.not_set:
        return []
    lines = [f"  env {name} is not set" + (f": {description}" if description else "") for name, description in entries.not_set.items()]
    return [*lines, f"  Fill them in in {entries.file}, then run {SCRIPT_NAME} again: a module whose path is not set names its own envs only then"]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    environ: Optional[Mapping[str, str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
) -> int:
    """Register every profile under the folder, printing one line per profile and its envs that are not set, or give 1 when the folder holds none."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    if not os.path.isdir(arguments.folder):
        say(SCRIPT_NAME, f"{os.path.abspath(arguments.folder)} is not a folder")
        return FAILURE_EXIT_CODE
    folders = find_profile_folders(arguments.folder)
    if not folders:
        say(SCRIPT_NAME, f"no {PROFILE_FILE_NAME} under {os.path.abspath(arguments.folder)}")
        return FAILURE_EXIT_CODE
    try:
        machine = machine or this_machine(environ, platform.system())
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    root = Path(engine_root or ENGINE_ROOT)
    any_launcher = False
    for folder in folders:
        entries = add_env_entries(folder, home_folder=str(machine.home), engine_root=str(root), environ=environ)
        if entries.problem:
            say(SCRIPT_NAME, f"no env was added to {entries.file}: {entries.problem}")
        ready = ready_profile(folder, engine_root=root, machine=machine, environ=environ)
        for line in ready.lines:
            say(SCRIPT_NAME, line)
        print(profile_line(ready))
        for line in env_lines(entries):
            print(line)
        any_launcher = any_launcher or bool(ready.launchers)
    if any_launcher:
        for line in path_lines(bin_folder_of(root), machine.platform, environ.get("PATH", "")):
            print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
