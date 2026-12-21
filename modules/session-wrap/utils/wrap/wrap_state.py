"""wrap_state.py: print the state of a session for the wrap: when it began, the values it kept, and the files that changed since it began.

Usage: engine.py run <module path> wrap-state [--folder <folder> ...] [--session <identifier>] [--hours <hours>]
The session defaults to the session's identifier variable, and its state folder comes from the places file of the session's wired folder.
With no session, the script works without the session's values: it lists the files changed in the last `--hours` hours.
The scan of a folder skips each folder whose name starts with a dot (a project's module folder excepted), each wired folder, the state folder, each link to a folder, and whatever it cannot read. Each list prints a fixed number of lines at most, then `and <n> more`.
It changes nothing, and exits 2 when the session that it names cannot be used.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Iterator, List, Mapping, Optional, Tuple

from baseline.file_names import PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.files.python_file import load_python_file
from lib.sessions.values import given_session_id, read_values

wrap_session = load_python_file(Path(__file__).resolve().parent / "wrap_session.py", once=True)
SessionError = wrap_session.SessionError
existing_session_folder = wrap_session.existing_session_folder

# CONSTANTS ---------------------------------------------------------------- #

MAX_LISTED_LINES = 100
NO_SESSION_EXIT_CODE = 2
# How far back the scan looks when no session is known.
DEFAULT_HOURS = 12
SECONDS_PER_HOUR = 3600

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Read the folders to scan besides the working folder, the session, and the hours to look back without a session."""
    parser = argparse.ArgumentParser(prog="wrap_state.py", description="Print the state of a session for the wrap.")
    parser.add_argument("--folder", action="append", default=[], help="a folder to scan besides the working folder")
    parser.add_argument("--session", default=None, help="the session's identifier, else the session's own")
    parser.add_argument("--hours", type=float, default=DEFAULT_HOURS, help="how many hours back to scan when no session is known")
    return parser.parse_args(argv)


def stamp(seconds: float) -> str:
    """Write a time in local time to the second."""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(seconds))


def session_start(session_folder: Path) -> float:
    """Give when a session's folder was created: its birth time where the system gives one, else the earliest of its times."""
    status = session_folder.stat()
    birth = getattr(status, "st_birthtime", None)
    return birth if birth is not None else min(status.st_ctime, status.st_mtime, status.st_atime)


def is_wired(folder: Path) -> bool:
    """Tell whether a folder holds a wiring's log, false when it cannot be read."""
    try:
        return (folder / WIRING_LOG_FILE_NAME).is_file()
    except OSError:
        return False


def is_scanned(folder: Path, skipped: Optional[Path]) -> bool:
    """Tell whether the scan goes into a folder: not a link, not a dot folder other than a project's module folder, not the skipped folder."""
    try:
        if folder.is_symlink():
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


def print_section(title: str, lines: List[str]) -> None:
    """Print a titled section, with `none` for an empty one and `and <n> more` after the most lines that a list shows."""
    print(f"{title}:")
    for line in lines[:MAX_LISTED_LINES] or ["none"]:
        print(f"  {line}")
    if len(lines) > MAX_LISTED_LINES:
        print(f"  and {len(lines) - MAX_LISTED_LINES} more")


# CORE - SESSION STATE ---------------------------------------------------------------- #


def print_session(arguments: argparse.Namespace, environ: Mapping[str, str]) -> Tuple[float, Optional[Path]]:
    """Print the session's lines and give the time the scan starts from and the state folder to skip. Raises SessionError, ScriptSessionError, or ValueError for a session that cannot be used."""
    session_id = given_session_id(arguments.session, environ)
    if session_id is None:
        since = time.time() - arguments.hours * SECONDS_PER_HOUR
        print("Session: none: no session's identifier is known, so the session's values are left out")
        print(f"Since: {stamp(since)}")
        return since, None
    state_folder = session_state_folder(environ)
    since = session_start(existing_session_folder(state_folder, session_id))
    print(f"Session: {session_id}")
    print(f"Began: {stamp(since)}")
    values = read_values(state_folder, session_id)
    print_section("Kept values", [f"{name}: {value}" for name, value in sorted(values.items())])
    return since, state_folder.resolve()


def print_changed_files(scanned: Path, since: float, skipped: Optional[Path]) -> None:
    """Print the files changed since a time under one scanned folder."""
    found = changed_files(scanned, since, skipped)
    print_section(f"Changed files in {scanned}", [f"{path} ({stamp(modified)})" for path, modified in found])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the session's state, or exit 2 when the session it names cannot be used."""
    arguments = parse_arguments(argv)
    try:
        since, skipped = print_session(arguments, os.environ if environ is None else environ)
    except (SessionError, ScriptSessionError, ValueError) as error:
        print(f"wrap_state.py: no session: {error}", file=sys.stderr)
        return NO_SESSION_EXIT_CODE
    for scanned in [Path.cwd(), *(Path(path) for path in arguments.folder)]:
        print_changed_files(scanned, since, skipped)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
