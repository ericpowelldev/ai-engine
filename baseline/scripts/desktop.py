"""desktop.py: point the desktop app of a brand of agent at a profile's wired folder for this machine, or undo it.

Usage: run.sh desktop set --profile <folder> --brand <brand> [--home <folder>]
       run.sh desktop clear [--brand <brand>]
The wired folder must hold the launch facts of its brand, so the profile is wired for the brand first.
The app must be quit completely and opened again after either command.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import Optional, Sequence

from baseline.file_names import ENGINE_ROOT, LAUNCH_FACTS_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.desktop import DesktopRefusal, clear_desktop_settings, set_desktop_setting
from baseline.launching.launch_facts import DesktopFacts, read_launch_facts
from baseline.launching.path_entry import Machine, this_machine
from baseline.launching.windows_path import run_powershell
from baseline.profiles.profile_file import read_profile_file
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.wired_folder.location import wired_folder_of
from lib.files.files import read_json_object

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "desktop"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `desktop`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME,description="Point the desktop app of a brand of agent at a profile's wired folder, or undo it.")
    commands = parser.add_subparsers(dest="command", required=True)
    set_command = commands.add_parser("set", help="point the brand's desktop app at the profile's wired folder")
    set_command.add_argument("--profile", required=True, help="the profile's folder")
    set_command.add_argument("--brand", required=True, help="the brand of agent whose desktop app is pointed")
    set_command.add_argument("--home", help="the home folder (by default the one the environment names)")
    clear_command = commands.add_parser("clear", help="undo what set did")
    clear_command.add_argument("--brand", help="the brand whose setting is undone (by default every brand)")
    return parser.parse_args(argv)


def machine_of(home_argument: Optional[str]) -> Machine:
    """Describe this machine, with the home folder given or else the one the environment names, or refuse when no home folder is known."""
    try:
        return this_machine(os.environ, platform.system(), home_argument)
    except ValueError as error:
        raise DesktopRefusal(f"{error}: pass --home") from error


def read_desktop_facts(wired_folder: Path, brand: str) -> DesktopFacts:
    """Read the desktop facts from the launch facts in a wired folder, or refuse when there are none."""
    file = wired_folder / LAUNCH_FACTS_FILE_NAME
    if not file.is_file():
        raise DesktopRefusal(f"{file} is missing: wire the profile for the brand {brand!r} first")
    try:
        facts, problem = read_launch_facts(read_json_object(file))
    except (OSError, ValueError) as error:
        raise DesktopRefusal(f"{file} cannot be read: {error}")
    if facts is None:
        raise DesktopRefusal(f"{file} is not usable: {problem}")
    if facts.desktop is None:
        raise DesktopRefusal(f"the brand {brand!r} hands no desktop facts, so it has no desktop-app setting")
    return facts.desktop


# CORE - DESKTOP SETTING SCRIPT ---------------------------------------------------------------- #


def set_for_profile(engine_root: Path, profile_folder: Path, brand: str, machine: Machine) -> str:
    """Point the brand's desktop app at the profile's own wired folder for the brand, and give the line to show."""
    issues = Issues()
    profile = read_profile_file(str(profile_folder), str(machine.home), str(engine_root), issues)
    if profile is None:
        raise DesktopRefusal("; ".join(issue.message for issue in issues))
    wired_folder = wired_folder_of(Path(profile.folder), brand, profile.name)
    desktop = read_desktop_facts(wired_folder, brand)
    return set_desktop_setting(engine_root, brand, desktop, Path(profile.folder), wired_folder, machine)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, engine_root: Optional[str] = None) -> None:
    """Run `set` or `clear` for the engine's root, or the one given, printing the reason and exiting 2 when the command is refused."""
    arguments = parse_arguments(argv)
    root = Path(engine_root or ENGINE_ROOT)
    try:
        if arguments.command == "set":
            lines = [set_for_profile(root, Path(arguments.profile), arguments.brand, machine_of(arguments.home))]
        else:
            lines = clear_desktop_settings(root, arguments.brand, run_powershell)
    except DesktopRefusal as refusal:
        say(SCRIPT_NAME, str(refusal))
        raise SystemExit(USAGE_EXIT_CODE)
    for line in lines:
        print(line)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
