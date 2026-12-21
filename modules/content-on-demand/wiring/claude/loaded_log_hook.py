"""loaded_log_hook.py: the action of Claude's hooks after a skill loads and when a prompt expands a command, which adds the name of the skill or the command to the session's loaded log.

It reads the hook's JSON on standard input. A worker's call, an input without a name, and an invalid session record nothing. It prints nothing and always exits 0.

Usage: engine.py run --wired <wired folder> <module path> loaded-log <state folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Sequence

from lib.files.python_file import load_python_file

event_input = load_python_file(Path(__file__).resolve().parent / "event_input.py", once=True)
loaded_log = load_python_file(event_input.LOADING_FOLDER / "loaded_log.py", once=True)
add_loaded = loaded_log.add_loaded
clean_name = loaded_log.clean_name

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, event_text: Optional[str] = None) -> int:
    """Read the event and record the name it loaded, giving 0 whatever happens."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        event = event_input.read_event(event_text)
        name = clean_name(event_input.loaded_name(event))
        if len(arguments) == 1 and arguments[0] and not event_input.is_workers_call(event):
            add_loaded(Path(arguments[0]), event_input.session_id(event), name)
    except Exception:  # the log never stops the work, so any problem records nothing
        pass
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
