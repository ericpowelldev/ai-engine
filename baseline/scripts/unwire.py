"""unwire.py: take back what wiring wrote, for one profile or for everything this machine knows.

With `--profile`, it removes that profile's wired folders (only those of one brand when `--brand` names it), its launchers, and the desktop-app settings that point at it (of that brand only, likewise).
With `--all`, it removes the wired folders of every known profile, every launcher, the entry on the machine's path, and the desktop-app settings, from the record, so that the engine's `.local/` holds only the list of known profiles.

Usage: run.sh unwire --profile <folder> [--brand <brand>]
       run.sh unwire --all

It prints one line per removed path (`removed <path>`) and one line per wiring issue (`issue: <source>: <message>`). Other lines go to stderr. It exits 1 when the command is refused or a wiring issue is left.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence

from baseline.connectors.wiring_load import brand_problem
from baseline.file_names import ENGINE_ROOT, LOCAL_FOLDER_NAME, RECORD_FILE_NAME, WIRED_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching import windows_path
from baseline.launching.desktop import DESKTOP_KEY, DesktopRefusal, clear_desktop_settings, clear_profile_desktop_settings
from baseline.launching.launchers import remove_all_launchers, remove_profile_launchers
from baseline.launching.path_entry import bin_folder_of, load_record, remove_path_entry
from baseline.profiles.known import list_known_profiles
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say
from baseline.wired_folder.unwire import unwire_all, unwire_folder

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
    parser = argparse.ArgumentParser(prog=f"run.sh {SCRIPT_NAME}", description="Take back what wiring wrote, for one profile or for everything.", allow_abbrev=False)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--profile", help="the profile's folder")
    target.add_argument("--all", action="store_true", help="every known profile, every launcher, the entry on the machine's path, and the desktop-app settings")
    parser.add_argument("--brand", help="with --profile, only this brand's wired folders and launchers")
    arguments = parser.parse_args(argv)
    if arguments.brand is not None and arguments.profile is None:
        parser.error("--brand goes with --profile")
    return arguments


def wired_root_of(profile_folder: str) -> Path:
    """Give the folder that holds a profile's wired folders, by brand."""
    return Path(profile_folder) / LOCAL_FOLDER_NAME / WIRED_FOLDER_NAME


def unwire_brand(wired_root: Path, brand: str, unwiring: Unwiring) -> None:
    """Unwire each wired folder of one brand under a profile's wired root."""
    for log_path in sorted((wired_root / brand).glob(f"*/{WIRING_LOG_FILE_NAME}")):
        unwire_folder(log_path, wired_root, unwiring.issues, unwiring.removed)


def clear_recorded_desktop_settings(engine_root: Path, run: windows_path.PowerShellRunner) -> List[str]:
    """Undo every recorded desktop-app setting, giving no line when none is recorded."""
    record, lines = load_record(engine_root)
    if record is None or not record.get(DESKTOP_KEY):
        return lines
    try:
        return clear_desktop_settings(engine_root, None, run)
    except DesktopRefusal as refusal:
        return [str(refusal)]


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


def clear_profile_desktop(engine_root: Path, profile_folder: str, brand: Optional[str], run: windows_path.PowerShellRunner) -> List[str]:
    """Undo each recorded desktop-app setting that points at the profile's wired folders, only the one of a brand when it is named."""
    try:
        return clear_profile_desktop_settings(engine_root, Path(profile_folder), brand, run)
    except DesktopRefusal as refusal:
        return [str(refusal)]


def unwire_profile(engine_root: Path, profile_folder: str, brand: Optional[str], run: windows_path.PowerShellRunner) -> Unwiring:
    """Remove a profile's wired folders, its launchers, and the desktop-app settings that point at it, only those of one brand when it is named."""
    unwiring = Unwiring()
    wired_root = wired_root_of(profile_folder)
    if brand is None:
        unwiring.removed += unwire_all(wired_root, unwiring.issues)
    else:
        unwire_brand(wired_root, brand, unwiring)
    unwiring.lines += remove_profile_launchers(engine_root, Path(profile_folder), brand)
    unwiring.lines += clear_profile_desktop(engine_root, profile_folder, brand, run)
    return unwiring


def unwire_everything(engine_root: Path, run: windows_path.PowerShellRunner) -> Unwiring:
    """Remove the wired folders of every known profile, every launcher, the entry on the machine's path, and the desktop-app settings, leaving only the list of known profiles."""
    unwiring = Unwiring()
    known, unwiring.lines = list_known_profiles(engine_root)
    for profile in known:
        unwiring.removed += unwire_all(wired_root_of(profile.path), unwiring.issues)
    unwiring.lines += remove_all_launchers(engine_root)
    unwiring.lines += remove_path_entry(engine_root, run)
    unwiring.lines += clear_recorded_desktop_settings(engine_root, run)
    unwiring.lines += tidy_engine_local(engine_root)
    return unwiring


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(
    argv: Optional[Sequence[str]] = None,
    engine_root: Optional[str] = None,
    run: windows_path.PowerShellRunner = windows_path.run_powershell,
) -> int:
    """Unwire one profile or everything, and print what was removed and each issue."""
    arguments = parse_arguments(argv)
    root = Path(engine_root or ENGINE_ROOT)
    if arguments.all:
        unwiring = unwire_everything(root, run)
    else:
        folder = os.path.abspath(arguments.profile)
        problem = brand_problem(arguments.brand) if arguments.brand is not None else None
        if not os.path.isdir(folder):
            problem = f"{folder} is not a folder"
        if problem:
            say(SCRIPT_NAME, problem)
            return FAILURE_EXIT_CODE
        unwiring = unwire_profile(root, folder, arguments.brand, run)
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
