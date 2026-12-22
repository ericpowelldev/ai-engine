"""desktop.py: print the line that points the desktop app of a brand of agent at a profile's wired folder for this machine.

Usage: engine.py desktop --profile <folder> --brand <brand>
The wired folder must hold the launch facts of its brand, so the profile is wired for the brand first.
It prints the line that the architect adds, and writes nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT, LAUNCH_FACTS_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.launching.desktop import DesktopRefusal, desktop_lines
from baseline.features.launching.launch_facts import DesktopFacts, read_launch_facts
from baseline.features.launching.machine import home_folder_of, machine_platform
from baseline.features.profiles.profile_file import read_profile_file
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.features.wired_folder.location import wired_folder_of
from lib.files.files import read_json_object

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "desktop"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `desktop`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Print the line that points the desktop app of a brand of agent at a profile's wired folder.", allow_abbrev=False)
    parser.add_argument("--profile", required=True, help="the profile's folder")
    parser.add_argument("--brand", required=True, help="the brand of agent whose desktop app is pointed")
    return parser.parse_args(argv)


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


# CORE - DESKTOP LINES SCRIPT ---------------------------------------------------------------- #


def lines_for_profile(engine_root: Path, profile_folder: Path, brand: str, home_folder: str, platform_kind: str) -> List[str]:
    """Give the lines that point the brand's desktop app at the profile's own wired folder for the brand."""
    issues = Issues()
    profile = read_profile_file(str(profile_folder), home_folder, str(engine_root), issues)
    if profile is None:
        raise DesktopRefusal("; ".join(issue.message for issue in issues))
    wired_folder = wired_folder_of(Path(profile.folder), brand)
    desktop = read_desktop_facts(wired_folder, brand)
    return desktop_lines(desktop, brand, wired_folder, platform_kind)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, engine_root: Optional[str] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the lines for the engine's root, or the one given, printing the reason and returning 1 when the command is refused."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    root = Path(engine_root or ENGINE_ROOT)
    platform_kind = machine_platform(platform.system())
    home_folder = home_folder_of(environ, platform_kind)
    if home_folder is None:
        say(SCRIPT_NAME, "the home folder is not known")
        return FAILURE_EXIT_CODE
    try:
        lines = lines_for_profile(root, Path(arguments.profile), arguments.brand, home_folder, platform_kind)
    except DesktopRefusal as refusal:
        say(SCRIPT_NAME, str(refusal))
        return FAILURE_EXIT_CODE
    for line in lines:
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
