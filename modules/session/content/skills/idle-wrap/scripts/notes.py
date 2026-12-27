"""notes.py: keep a session's notes, the file `notes.md` in the session's folder of the sessions folder.

Usage: engine.py run <module path> notes append [<text>] [--session <identifier>]
       engine.py run <module path> notes show [--session <identifier>]
       engine.py run <module path> notes close [--session <identifier>]
`append` adds the text as a new dated entry at the end of `notes.md`, and takes the text from standard input when none is given.
`show` prints the session's open notes, or else those of the latest earlier session that started in the working folder, and writes nothing.
`close` renames the session's notes file, so that its notes are no longer open.
The session defaults to the session's identifier variable, and its sessions folder comes from the places file of the session's wired folder.
It exits 2 when there is no session to work on, and 1 when the text is empty, there is nothing to close, or the notes cannot be written.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path
from typing import List, Mapping, Optional, TextIO

from baseline.features.entry.script_output import FAILURE_EXIT_CODE
from baseline.features.entry.script_session import ScriptSessionError, script_sessions_folder
from lib.names.names import real_path
from lib.sessions.folders import SESSION_FOLDER_PATTERN, find_session_folder, session_folders
from lib.sessions.values import given_session_id

from .....features.session_target import TargetError, session_target
from .....features.values.session_origin import read_origin
from .....features.wrap.session_folder import NO_SESSION_EXIT_CODE, SessionError, existing_session_folder

# CONSTANTS ---------------------------------------------------------------- #

NOTES_FILE_NAME = "notes.md"
# The name of a closed notes file, numbered so that none is written over.
CLOSED_FILE_NAME = "notes-closed-{number}.md"
# The start of each entry, by the heading that `entry_text` writes.
ENTRY_START = re.compile(r"^(?=## \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$)", re.MULTILINE)
EMPTY_TEXT_EXIT_CODE = 1
NO_NOTES_EXIT_CODE = 1

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Read the action, the text, and the session."""
    parser = argparse.ArgumentParser(prog="notes.py", description="Keep a session's notes.")
    parser.add_argument("action", choices=["append", "show", "close"], help="what to do with the notes")
    parser.add_argument("text", nargs="?", default=None, help="the text of an entry to append, read from standard input when missing")
    parser.add_argument("--session", default=None, help="the session's identifier, else the session's own")
    return parser.parse_args(argv)


def entry_text(heading_time: float, text: str) -> str:
    """Build one entry: a heading with the local time to the second, and the text."""
    heading = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(heading_time))
    return f"## {heading}\n\n{text.strip()}\n\n"


# CORE - NOTES ---------------------------------------------------------------- #


def append_entry(notes: Path, text: str) -> None:
    """Add an entry at the end of a notes file, creating the file when it is missing."""
    with notes.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(entry_text(time.time(), text))


def open_notes(session_folder: Path) -> str:
    """Give the text of a session's open notes, or an empty text when it has none or they cannot be read."""
    try:
        return (session_folder / NOTES_FILE_NAME).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def newest_first(text: str) -> str:
    """Give the text of the notes with the newest entry first, so that a report that cuts the end leaves out the oldest."""
    entries = [entry.strip() for entry in ENTRY_START.split(text) if entry.strip()]
    return "\n\n".join(reversed(entries))


def session_id_of_folder(session_folder: Path) -> str:
    """Give the identifier in the name of a session's folder."""
    return SESSION_FOLDER_PATTERN.fullmatch(session_folder.name).group(2)


def shown_folder(sessions_folder: Path, session_id: Optional[str], working_folder: str) -> Optional[Path]:
    """Give the folder of the session whose notes show: the session's own when it has open notes, else that of the latest earlier session that has them and started in the same folder, which is the working folder when the session's own origin is not known."""
    own = find_session_folder(sessions_folder, session_id) if session_id else None
    if own is not None and open_notes(own):
        return own
    folders = session_folders(sessions_folder)
    earlier = folders[: folders.index(own)] if own in folders else folders
    own_origin = read_origin(own) if own is not None else None
    here = real_path(own_origin.folder if own_origin is not None else working_folder)
    for folder in reversed(earlier):
        # The notes are looked for first, so that only the few sessions that have some are read further.
        if not open_notes(folder):
            continue
        origin = read_origin(folder)
        if origin is not None and real_path(origin.folder) == here:
            return folder
    return None


def close_notes(session_folder: Path) -> bool:
    """Rename a session's notes file to the first free name of a closed one, or give False when it has no notes file."""
    notes = session_folder / NOTES_FILE_NAME
    if not notes.is_file():
        return False
    number = 1
    while (session_folder / CLOSED_FILE_NAME.format(number=number)).exists():
        number += 1
    notes.rename(session_folder / CLOSED_FILE_NAME.format(number=number))
    return True


def show(given_session: Optional[str], environ: Mapping[str, str]) -> int:
    """Print the open notes that show for the session and the working folder, after the session's identifier and the file's path."""
    try:
        session_id = given_session_id(given_session, environ)
        sessions_folder = script_sessions_folder(environ)
    except (ScriptSessionError, ValueError) as error:
        print(f"notes.py: no session: {error}", file=sys.stderr)
        return NO_SESSION_EXIT_CODE
    folder = shown_folder(sessions_folder, session_id, os.getcwd())
    if folder is not None:
        print(f"Open notes of the session {session_id_of_folder(folder)}, in {folder / NOTES_FILE_NAME}:\n\n{newest_first(open_notes(folder))}")
    return 0


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None, stdin: Optional[TextIO] = None) -> int:
    """Do the action on the notes and give the exit code."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    if arguments.action == "show":
        return show(arguments.session, environ)
    try:
        folder = existing_session_folder(*session_target(arguments.session, environ))
    except (SessionError, TargetError) as error:
        print(f"notes.py: no session: {error}", file=sys.stderr)
        return NO_SESSION_EXIT_CODE
    if arguments.action == "close":
        try:
            closed = close_notes(folder)
        except OSError as error:
            print(f"notes.py: the notes cannot be closed: {error}", file=sys.stderr)
            return FAILURE_EXIT_CODE
        if not closed:
            print("notes.py: nothing to close: the session has no open notes", file=sys.stderr)
            return NO_NOTES_EXIT_CODE
        return 0
    text = arguments.text if arguments.text is not None else (stdin or sys.stdin).read()
    if not text.strip():
        print("notes.py: nothing to append: the text is empty", file=sys.stderr)
        return EMPTY_TEXT_EXIT_CODE
    try:
        append_entry(folder / NOTES_FILE_NAME, text)
    except OSError as error:
        print(f"notes.py: the notes cannot be written: {error}", file=sys.stderr)
        return FAILURE_EXIT_CODE
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
