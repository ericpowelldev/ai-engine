"""guard.py: the action of Claude's hook before a file write, which blocks the write of a file whose piece the session has not loaded.

It reads the hook's JSON on standard input. A write passes unless the file's path, relative to the project's folder, matches a piece of the pieces file that the session's loaded log does not list: then it names the pieces on standard error and exits 2, which blocks the write. A worker's call, an input without a file or a session, and any problem of the script let the write pass with exit 0.

Usage: engine.py run --wired <wired folder> <module path> guard <state folder> <pieces file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from lib.files.python_file import load_python_file
from lib.patterns.file_patterns import relative_path
from lib.sessions.values import session_folder

event_input = load_python_file(Path(__file__).resolve().parent / "event_input.py", once=True)
loaded_log = load_python_file(event_input.LOADING_FOLDER / "loaded_log.py", once=True)
read_loaded = loaded_log.read_loaded
pieces = load_python_file(event_input.LOADING_FOLDER / "pieces.py", once=True)
blocked_message = pieces.blocked_message
missing_pieces = pieces.missing_pieces
read_pieces = pieces.read_pieces

# CONSTANTS ---------------------------------------------------------------- #

PASS_EXIT_CODE = 0
BLOCK_EXIT_CODE = 2

# HELPERS ---------------------------------------------------------------- #


def block_message(arguments: Sequence[str], event: Mapping, environ: Mapping[str, str]) -> Optional[str]:
    """Give the message that blocks the write the event is about, or None when it passes."""
    if len(arguments) != 2 or event_input.is_workers_call(event):
        return None
    file_path = event_input.written_file(event)
    folder = session_folder(Path(arguments[0]), event_input.session_id(event))
    if not file_path or folder is None:
        return None
    path = relative_path(file_path, event_input.base_folder(event, environ))
    missing = missing_pieces(read_pieces(Path(arguments[1])), read_loaded(folder), path)
    return blocked_message(path, missing) if missing else None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Read the event, and block the write with exit 2 when a piece it needs is not loaded, else give 0."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        message = block_message(arguments, event_input.read_event(event_text), os.environ if environ is None else environ)
    except Exception:  # any problem of the guard lets the write pass, so that it never stops the work
        return PASS_EXIT_CODE
    if message is None:
        return PASS_EXIT_CODE
    print(message, file=sys.stderr)
    return BLOCK_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
