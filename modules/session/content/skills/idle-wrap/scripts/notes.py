"""notes.py: keep a session's notes, the file `notes.md` in the session's folder of the sessions folder.

Usage: engine.py run <module path> notes append [<text>] [--session <identifier>]
`append` adds the text as a new dated entry at the end of `notes.md`, and takes the text from standard input when none is given.
The session defaults to the session's identifier variable, and its sessions folder comes from the places file of the session's wired folder.
It exits 2 when there is no session to write to, and 1 when the text is empty.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import List, Mapping, Optional, TextIO

from .....features.session_target import TargetError, session_target
from .....features.wrap.session_folder import NO_SESSION_EXIT_CODE, SessionError, existing_session_folder

# CONSTANTS ---------------------------------------------------------------- #

NOTES_FILE_NAME = "notes.md"
EMPTY_TEXT_EXIT_CODE = 1

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Read the action, the text, and the session."""
    parser = argparse.ArgumentParser(prog="notes.py", description="Keep a session's notes.")
    parser.add_argument("action", choices=["append"], help="what to do with the notes")
    parser.add_argument("text", nargs="?", default=None, help="the text of the entry, read from standard input when missing")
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


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None, stdin: Optional[TextIO] = None) -> int:
    """Append the entry to the session's notes, or exit 2 when there is no session and 1 when the text is empty."""
    arguments = parse_arguments(argv)
    try:
        folder = existing_session_folder(*session_target(arguments.session, os.environ if environ is None else environ))
    except (SessionError, TargetError) as error:
        print(f"notes.py: no session: {error}", file=sys.stderr)
        return NO_SESSION_EXIT_CODE
    text = arguments.text if arguments.text is not None else (stdin or sys.stdin).read()
    if not text.strip():
        print("notes.py: nothing to append: the text is empty", file=sys.stderr)
        return EMPTY_TEXT_EXIT_CODE
    append_entry(folder / NOTES_FILE_NAME, text)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
