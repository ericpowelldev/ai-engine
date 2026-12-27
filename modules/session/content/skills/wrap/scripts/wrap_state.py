"""wrap_state.py: print the state of a session for the wrap: when it began, the values it kept, the repos it touched, the files that the agent wrote, the other files that changed since it began, and what is left over.

Usage: engine.py run <module path> wrap-state [--folder <folder> ...] [--session <identifier>] [--hours <hours>] [--fetch]
The session defaults to the session's identifier variable, and its sessions folder comes from the places file of the session's wired folder.
With no session, the script works without the session's values: it looks back over the last `--hours` hours.
The repos are those of the working folder, of the folder that the session started in, of each file that the agent wrote, and of each `--folder`. With `--fetch`, each one is fetched first, which also drops the remote branches that are gone.
The scan of a folder skips each folder whose name starts with a dot (a project's module folder excepted), each wired folder, the sessions folder, each link to a folder, and whatever it cannot read. Each list prints at most the lines that the profile's limit `script_output.wrap_lines` allows, then `and <n> more`.
What cannot be read is left out, and one line names it. The script removes nothing and changes nothing but by the fetch, and exits 2 when the profile cannot be resolved or the session that it names cannot be used.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import List, Mapping, Optional

from baseline.features.entry.script_output import say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_limits, session_places
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.places import Places
from lib.names.system_paths import native_path
from lib.options.limits import ONE_OR_MORE
from lib.sessions.folders import started_of
from lib.sessions.values import DamagedValuesError, given_session_id, read_values

from .....features.wrap.changed_files import changed_files
from .....features.wrap.leftovers import Leftovers, find_leftovers
from .....features.wrap.repo_states import RepoState
from .....features.wrap.repos import fetch_and_prune, read_repos
from .....features.wrap.session_evidence import SECONDS_PER_HOUR, Evidence, WrappedSession, attempted, gather_evidence
from .....features.wrap.session_folder import NO_SESSION_EXIT_CODE, SessionError, existing_session_folder
from .....features.wrap.wiring.shared.temporary_files import temporary_folder
from .....features.wrap.wrap_text import leftover_lines, listed, repo_lines, stamp, written_lines

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "wrap_state.py"
# The group and the name of the limit on the lines of one list.
LIMIT_GROUP = "script_output"
LINES_LIMIT = "wrap_lines"
# How far back the scan looks when no session is known.
DEFAULT_HOURS = 12

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Read the folders to look at besides the working folder, the session, the hours to look back without a session, and whether to fetch."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the state of a session for the wrap.")
    parser.add_argument("--folder", action="append", default=[], help="a folder to look at besides the working folder")
    parser.add_argument("--session", default=None, help="the session's identifier, else the session's own")
    parser.add_argument("--hours", type=float, default=DEFAULT_HOURS, help="how many hours back to look when no session is known")
    parser.add_argument("--fetch", action="store_true", help="fetch each repo first, and drop its remote branches that are gone")
    return parser.parse_args(argv)


def listed_line_limit(places: Places, environ: Mapping[str, str]) -> int:
    """Give the most lines that a list shows, from the profile that the places name, raising ScriptSessionError when it cannot be resolved."""
    resolved = resolve_script_profile(environ, places.engine_root, Issues(), places.profile_folder, places.project_profile_folder)
    return script_limits(resolved, SCRIPT_NAME, LIMIT_GROUP, {LINES_LIMIT: ONE_OR_MORE})[LINES_LIMIT]


def refused(reason: str) -> int:
    """Say why the script cannot run, and give its exit code."""
    say(SCRIPT_NAME, reason)
    return NO_SESSION_EXIT_CODE


def print_lines(lines: List[str]) -> None:
    """Print some lines."""
    for line in lines:
        print(line)


# CORE - READING ---------------------------------------------------------------- #


def find_session(arguments: argparse.Namespace, environ: Mapping[str, str], sessions_folder: Path, now: float) -> WrappedSession:
    """Give the session that is wrapped, or the time to look back to when none is known, raising SessionError or ValueError for a session that cannot be used."""
    session_id = given_session_id(arguments.session, environ)
    if session_id is None:
        return WrappedSession(now - arguments.hours * SECONDS_PER_HOUR)
    folder = existing_session_folder(sessions_folder, session_id)
    return WrappedSession(started_of(folder), session_id, folder)


def read_touched_repos(evidence: Evidence, folders: List[Path], is_fetched: bool) -> List[RepoState]:
    """Read each repo of the scanned folders, the first of them being the working folder, of the folder that the session started in, and of the files that it wrote."""
    started_in = [evidence.start_folder] if evidence.start_folder else []
    written_in = dict.fromkeys(os.path.dirname(path) for path in evidence.written)
    paths = [*map(str, folders), *started_in, *written_in]
    fetch = fetch_and_prune if is_fetched else None
    return attempted("the state of the repos", lambda: read_repos(paths, evidence.traces, evidence.in_use_since, [str(folders[0]), *started_in], fetch), [], evidence.missing)


def read_leftovers(evidence: Evidence, repos: List[RepoState], places: Places) -> Optional[Leftovers]:
    """Find what is left over in the places for temporary files and among the untracked files of the repos, or give None when the search fails."""
    untracked = [path for state in repos for path in state.untracked]
    folder = temporary_folder(places.profile_folder)
    return attempted("the leftovers", lambda: find_leftovers(evidence.traces, folder, evidence.leftover_patterns, untracked, evidence.in_use_since), None, evidence.missing)


# CORE - PRINTING ---------------------------------------------------------------- #


def print_session(session: WrappedSession, missing: List[str]) -> None:
    """Print the session's identifier, when it began, and one line on all that is missing."""
    if session.folder is None:
        print("Session: none: no session's identifier is known, so the session's values are left out")
        print(f"Since: {stamp(session.since)}")
    else:
        print(f"Session: {session.session_id}")
        print(f"Began: {stamp(session.since)}")
    if missing:
        print(f"Missing: {'; '.join(missing)}")


def print_values(session: WrappedSession, sessions_folder: Path, most: int) -> None:
    """Print the values that a known session kept, or why they cannot be read."""
    if session.folder is None:
        return
    try:
        values = read_values(sessions_folder, session.session_id)
        lines = [f"{name}: {value}" for name, value in sorted(values.items())]
    except DamagedValuesError as error:
        lines = [str(error)]
    print_lines(listed("Kept values", lines, most) or ["Kept values: none"])


def print_changed_files(scanned: Path, session: WrappedSession, evidence: Evidence, sessions_folder: Path, most: int) -> None:
    """Print the files under one scanned folder that changed since the session began and that the agent did not write."""
    skipped = sessions_folder.resolve() if session.folder else None
    found = [f"{path} ({stamp(modified)})" for path, modified in changed_files(scanned, session.since, skipped) if not evidence.traces.wrote(path)]
    title = f"Other changed files in {scanned}"
    print_lines(listed(title, found, most) or [f"{title}: none"])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def print_state(arguments: argparse.Namespace, environ: Mapping[str, str], places: Places, session: WrappedSession, now: float, most: int) -> None:
    """Read everything about the session, then print it in sections."""
    sessions_folder = Path(places.sessions_folder)
    folders = [Path.cwd(), *(Path(os.path.abspath(native_path(folder))) for folder in arguments.folder)]
    evidence = gather_evidence(session, environ, now)
    repos = read_touched_repos(evidence, folders, arguments.fetch)
    leftovers = read_leftovers(evidence, repos, places)

    print_session(session, evidence.missing)
    print_values(session, sessions_folder, most)
    for state in repos:
        print_lines(repo_lines(state, repos, evidence.traces, most))
    if evidence.is_transcript_read:
        print_lines(written_lines(evidence.written, most))
    for scanned in dict.fromkeys(folders):
        print_changed_files(scanned, session, evidence, sessions_folder, most)
    if leftovers is not None:
        print_lines(leftover_lines(leftovers, most))


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the session's state, or exit 2 when the profile or the session it names cannot be used."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    now = time.time()
    try:
        places = session_places(environ)
    except ScriptSessionError as error:
        return refused(f"no session: {error}")
    try:
        most = listed_line_limit(places, environ)
    except ScriptSessionError as error:
        return refused(str(error))
    try:
        session = find_session(arguments, environ, Path(places.sessions_folder), now)
    except (SessionError, ValueError) as error:
        return refused(f"no session: {error}")
    print_state(arguments, environ, places, session, now, most)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
