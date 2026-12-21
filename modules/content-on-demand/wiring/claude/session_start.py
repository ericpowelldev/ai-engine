"""session_start.py: the action of Claude's hook at the start of a session, which clears the loaded logs that the session's start calls for.

It reads the hook's JSON on standard input. At a clear or a compaction, it removes the session's own loaded log, since the loaded pieces are no longer in the context. At a new session's start, it removes every session's loaded log older than the days given. It prints nothing and always exits 0.

Usage: engine.py run --wired <wired folder> <module path> session-start <state folder> <keep days>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Sequence

from lib.files.python_file import load_python_file

event_input = load_python_file(Path(__file__).resolve().parent / "event_input.py", once=True)
loaded_log = load_python_file(event_input.LOADING_FOLDER / "loaded_log.py", once=True)
clear_old_logs = loaded_log.clear_old_logs
clear_session_log = loaded_log.clear_session_log

# CONSTANTS ---------------------------------------------------------------- #

# The ways a session starts that leave no loaded piece in its context.
CLEARED_SOURCES = ("clear", "compact")
NEW_SESSION_SOURCE = "startup"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, event_text: Optional[str] = None) -> int:
    """Read the event and clear the loaded logs it calls for, giving 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        event = event_input.read_event(event_text)
        if len(arguments) != 2 or not arguments[0] or not arguments[1].isdigit():
            return 0
        source = event_input.start_source(event)
        if source in CLEARED_SOURCES:
            clear_session_log(Path(arguments[0]), event_input.session_id(event))
        elif source == NEW_SESSION_SOURCE:
            clear_old_logs(Path(arguments[0]), int(arguments[1]))
    except Exception:  # clearing never stops a session's start, so any problem clears nothing
        pass
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
