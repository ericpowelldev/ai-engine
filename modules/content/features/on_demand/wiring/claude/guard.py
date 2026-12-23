"""guard.py: the action of Claude's hook before a file write, which blocks the write of a file whose skill the session has not loaded.

It reads the hook's JSON on standard input. A write passes unless the file's path, relative to the project's folder, matches a skill of the guard file that the session's loaded log does not list: then it prints the denial of the call as JSON, with the skills in its reason. A worker's call, an input without a file or a session, and any problem of the script print nothing, so the write passes. The exit code is always 0.

Usage: engine.py run --wired <wired folder> <module path> guard <sessions folder> <guard file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from lib.patterns.file_patterns import relative_path
from lib.sessions.folders import find_session_folder, is_valid_session_id

from ...guard_patterns import blocked_message, missing_skills
from ...loaded_log import read_loaded
from ...pattern_files import read_patterns
from . import event_input

# CONSTANTS ---------------------------------------------------------------- #

# The event of Claude that the guard answers.
EVENT = "PreToolUse"

# HELPERS ---------------------------------------------------------------- #


def block_message(arguments: Sequence[str], event: Mapping, environ: Mapping[str, str]) -> Optional[str]:
    """Give the message that blocks the write the event is about, or None when it passes."""
    if len(arguments) != 2 or event_input.is_workers_call(event):
        return None
    file_path = event_input.written_file(event)
    session_id = event_input.session_id(event)
    if not file_path or not is_valid_session_id(session_id):
        return None
    folder = find_session_folder(Path(arguments[0]), session_id)
    # A session with no folder has loaded no skill.
    loaded = read_loaded(folder) if folder is not None else []
    path = relative_path(file_path, event_input.base_folder(event, environ))
    missing = missing_skills(read_patterns(Path(arguments[1])), loaded, path)
    return blocked_message(path, missing) if missing else None


def denial(reason: str) -> str:
    """Render the JSON by which a hook of Claude denies the call of a tool, with the reason that the agent reads."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": EVENT, "permissionDecision": "deny", "permissionDecisionReason": reason}})


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, event_text: Optional[str] = None) -> int:
    """Read the event, print the denial of the write when a skill it needs is not loaded, and give 0."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        message = block_message(arguments, event_input.read_event(event_text), os.environ if environ is None else environ)
    except Exception:  # any problem of the guard lets the write pass, so that it never stops the work
        return 0
    if message is not None:
        print(denial(message))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
