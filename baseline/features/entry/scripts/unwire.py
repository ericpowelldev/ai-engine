"""unwire.py: take back what wiring wrote, for one profile or for everything this machine knows.

With `--profile`, it removes that profile's wired folders, its own and each project's (only those of one brand when `--brand` names it), and its launchers.
With `--all`, it removes the wired folders of every known profile and every launcher, and takes back the change to the machine that the record notes, so that the engine's `.local/` holds only the list of known profiles. `--profile` leaves that change.

Usage: engine.py unwire --profile <folder> [--brand <brand>]
       engine.py unwire --all

It prints one line per removed path or taken-back change (`removed <path>`) and one line per wiring issue (`issue: <source>: <message>`). Other lines go to stderr. It exits 1 when the command is refused or a wiring issue is left.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.features.wiring.wiring_load import brand_problem
from baseline.file_names import ENGINE_ROOT, LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.launching.launchers import load_record, remove_all_launchers, remove_profile_launchers
from baseline.features.launching.machine import Machine, bin_folder_of, this_machine
from baseline.features.launching.machine_changes import take_back_changes
from baseline.features.profiles.known import list_known_profiles
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.features.wired_folder.unwire import unwire_wired_folders

# TYPES ---------------------------------------------------------------- #


@dataclass
class Unwiring:
    """What an unwiring did: the paths removed, its wiring issues, and the lines to show."""

    removed: List[str] = field(default_factory=list)
    issues: Issues = field(default_factory=Issues)
    lines: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "unwire"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `unwire`."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Take back what wiring wrote, for one profile or for everything.", allow_abbrev=False)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--profile", help="the profile's folder")
    target.add_argument("--all", action="store_true", help="every known profile, and every launcher")
    parser.add_argument("--brand", help="with --profile, only this brand's wired folders and launchers")
    arguments = parser.parse_args(argv)
    if arguments.brand is not None and arguments.profile is None:
        parser.error("--brand goes with --profile")
    return arguments


def tidy_engine_local(engine_root: Path) -> List[str]:
    """Remove the record when nothing is left in it, and the launcher folder when it is empty, with a line for each that stays."""
    lines: List[str] = []
    record, more = load_record(engine_root)
    lines += more
    record_file = Path(engine_root) / LOCAL_FOLDER_NAME / RECORD_FILE_NAME
    if record is not None and not any(record.values()):
        record_file.unlink(missing_ok=True)
    elif record is not None:
        lines.append(f"{record_file} still lists what could not be taken back, so it stays")
    bin_folder = bin_folder_of(engine_root)
    if bin_folder.is_dir():
        if any(bin_folder.iterdir()):
            lines.append(f"{bin_folder} holds files that the record does not list, so it stays")
        else:
            bin_folder.rmdir()
    return lines


# CORE - UNWIRING ---------------------------------------------------------------- #


def unwire_profile(engine_root: Path, profile_folder: str, brand: Optional[str]) -> Unwiring:
    """Remove a profile's wired folders, its own and each project's, and its launchers, only those of one brand when it is named."""
    unwiring = Unwiring()
    unwiring.removed += unwire_wired_folders(Path(profile_folder), brand, unwiring.issues)
    unwiring.lines += remove_profile_launchers(engine_root, Path(profile_folder), brand)
    return unwiring


def unwire_everything(engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> Unwiring:
    """Remove the wired folders of every known profile, every launcher, and the change to the machine, leaving only the list of known profiles."""
    unwiring = Unwiring()
    known, unwiring.lines = list_known_profiles(engine_root)
    for profile in known:
        unwiring.removed += unwire_wired_folders(Path(profile.path), None, unwiring.issues)
    unwiring.lines += remove_all_launchers(engine_root)
    taken, left = take_back_changes(engine_root, machine, environ)
    unwiring.removed += taken
    unwiring.lines += left
    unwiring.lines += tidy_engine_local(engine_root)
    return unwiring


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    engine_root: Optional[str] = None,
    machine: Optional[Machine] = None,
    environ: Optional[Mapping[str, str]] = None,
) -> int:
    """Unwire one profile or everything, and print what was removed and each issue."""
    arguments = parse_arguments(argv)
    root = Path(engine_root or ENGINE_ROOT)
    if arguments.all:
        environ = os.environ if environ is None else environ
        unwiring = unwire_everything(root, machine or this_machine(environ, platform.system()), environ)
    else:
        folder = os.path.abspath(arguments.profile)
        problem = brand_problem(arguments.brand) if arguments.brand is not None else None
        if not os.path.isdir(folder):
            problem = f"{folder} is not a folder"
        if problem:
            say(SCRIPT_NAME, problem)
            return FAILURE_EXIT_CODE
        unwiring = unwire_profile(root, folder, arguments.brand)
    for path in unwiring.removed:
        print(f"removed {path}")
    for issue in unwiring.issues:
        print(f"issue: {issue.source}: {issue.message}")
    for line in unwiring.lines:
        say(SCRIPT_NAME, line)
    return FAILURE_EXIT_CODE if len(unwiring.issues) else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
