"""wrap_state.py: print the state of a session for the wrap: when it began, the values it kept, and the files that changed since it began.

Usage: engine.py run <module path> wrap-state [--folder <folder> ...] [--session <identifier>] [--hours <hours>]
The session defaults to the session's identifier variable, and its sessions folder comes from the places file of the session's wired folder.
With no session, the script works without the session's values: it lists the files changed in the last `--hours` hours.
The scan of a folder skips each folder whose name starts with a dot (a project's module folder excepted), each wired folder, the sessions folder, each link to a folder, and whatever it cannot read. Each list prints at most the lines that the profile's limit `script_output.wrap_lines` allows, then `and <n> more`.
It changes nothing, and exits 2 when the profile cannot be resolved or the session that it names cannot be used.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Iterator, List, Mapping, Optional, Tuple

from baseline.file_names import PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.entry.script_output import say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_limits, script_sessions_folder, session_places
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.places import Places
from lib.names.system_paths import is_link
from lib.options.limits import ONE_OR_MORE
from lib.sessions.folders import started_of
from lib.sessions.values import DamagedValuesError, given_session_id, read_values

from .....features.wrap.session_folder import NO_SESSION_EXIT_CODE, SessionError, existing_session_folder

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "wrap_state.py"
# The group and the name of the limit on the lines of one list.
LIMIT_GROUP = "script_output"
LINES_LIMIT = "wrap_lines"
# How far back the scan looks when no session is known.
DEFAULT_HOURS = 12
SECONDS_PER_HOUR = 3600

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Read the folders to scan besides the working folder, the session, and the hours to look back without a session."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the state of a session for the wrap.")
    parser.add_argument("--folder", action="append", default=[], help="a folder to scan besides the working folder")
    parser.add_argument("--session", default=None, help="the session's identifier, else the session's own")
    parser.add_argument("--hours", type=float, default=DEFAULT_HOURS, help="how many hours back to scan when no session is known")
    return parser.parse_args(argv)


def stamp(seconds: float) -> str:
    """Write a time in local time to the second."""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(seconds))


def is_wired(folder: Path) -> bool:
    """Tell whether a folder holds a wiring's log, false when it cannot be read."""
    try:
        return (folder / WIRING_LOG_PATH).is_file()
    except OSError:
        return False


def is_scanned(folder: Path, skipped: Optional[Path]) -> bool:
    """Tell whether the scan goes into a folder: not a link, not a dot folder other than a project's module folder, not the skipped folder."""
    try:
        if is_link(folder):
            return False
        if folder.name.startswith(".") and folder.name != PROJECT_MODULE_FOLDER_NAME:
            return False
        return skipped is None or folder.resolve() != skipped
    except (OSError, RuntimeError):
        return False


def changed_files(folder: Path, since: float, skipped: Optional[Path]) -> Iterator[Tuple[Path, float]]:
    """Yield each file under a folder changed after a time, leaving out what `is_scanned` leaves out, each wired folder, and each file that cannot be read."""
    for current, subfolders, files in os.walk(folder, followlinks=False):
        if is_wired(Path(current)):
            subfolders[:] = []
            continue
        subfolders[:] = [name for name in sorted(subfolders) if is_scanned(Path(current, name), skipped)]
        for name in sorted(files):
            path = Path(current, name)
            try:
                modified = path.stat().st_mtime
            except OSError:
                continue
            if modified > since:
                yield path, modified


def listed_line_limit(places: Places, environ: Mapping[str, str]) -> int:
    """Give the most lines that a list shows, from the profile that the places name, raising ScriptSessionError when it cannot be resolved."""
    resolved = resolve_script_profile(environ, places.engine_root, Issues(), places.profile_folder, places.project_profile_folder)
    return script_limits(resolved, SCRIPT_NAME, LIMIT_GROUP, {LINES_LIMIT: ONE_OR_MORE})[LINES_LIMIT]


def refused(reason: str) -> int:
    """Say why the script cannot run, and give its exit code."""
    say(SCRIPT_NAME, reason)
    return NO_SESSION_EXIT_CODE


def print_section(title: str, lines: List[str], most: int) -> None:
    """Print a titled section, with `none` for an empty one and `and <n> more` after the most lines that a list shows."""
    print(f"{title}:")
    for line in lines[:most] or ["none"]:
        print(f"  {line}")
    if len(lines) > most:
        print(f"  and {len(lines) - most} more")


# CORE - SESSION STATE ---------------------------------------------------------------- #


def print_session(arguments: argparse.Namespace, environ: Mapping[str, str], most: int) -> Tuple[float, Optional[Path]]:
    """Print the session's lines and give the time the scan starts from and the sessions folder to skip. Raises SessionError, ScriptSessionError, or ValueError for a session that cannot be used."""
    session_id = given_session_id(arguments.session, environ)
    if session_id is None:
        since = time.time() - arguments.hours * SECONDS_PER_HOUR
        print("Session: none: no session's identifier is known, so the session's values are left out")
        print(f"Since: {stamp(since)}")
        return since, None
    sessions_folder = script_sessions_folder(environ)
    since = started_of(existing_session_folder(sessions_folder, session_id))
    print(f"Session: {session_id}")
    print(f"Began: {stamp(since)}")
    try:
        values = read_values(sessions_folder, session_id)
        lines = [f"{name}: {value}" for name, value in sorted(values.items())]
    except DamagedValuesError as error:
        lines = [str(error)]
    print_section("Kept values", lines, most)
    return since, sessions_folder.resolve()


def print_changed_files(scanned: Path, since: float, skipped: Optional[Path], most: int) -> None:
    """Print the files changed since a time under one scanned folder."""
    found = changed_files(scanned, since, skipped)
    print_section(f"Changed files in {scanned}", [f"{path} ({stamp(modified)})" for path, modified in found], most)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the session's state, or exit 2 when the profile or the session it names cannot be used."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    try:
        places = session_places(environ)
    except ScriptSessionError as error:
        return refused(f"no session: {error}")
    try:
        most = listed_line_limit(places, environ)
    except ScriptSessionError as error:
        return refused(str(error))
    try:
        since, skipped = print_session(arguments, environ, most)
    except (SessionError, ScriptSessionError, ValueError) as error:
        return refused(f"no session: {error}")
    for scanned in [Path.cwd(), *(Path(path) for path in arguments.folder)]:
        print_changed_files(scanned, since, skipped, most)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
