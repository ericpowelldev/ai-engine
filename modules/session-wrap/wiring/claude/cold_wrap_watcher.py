"""The cold wrap's watcher file for Claude, which the wake adapter loads and calls on the input of the hook at each prompt.

It reads the session's identifier and the path of its transcript from the hook's input, and runs the module's neutral watcher on them.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from lib.files.python_file import load_python_file
from lib.forms.handed import text_of
from lib.sessions.watching import Clock

COLD_WRAP_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "cold_wrap"

cold_wrap = load_python_file(COLD_WRAP_FOLDER / "cold_wrap.py", once=True)

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch(event: dict, wired_folder: Path, module_key: str, clock: Clock) -> Optional[str]:
    """Watch the session of the hook's input with the settings of the module, and give the wake message, or None."""
    return cold_wrap.watch_session(text_of(event, "session_id"), text_of(event, "transcript_path"), wired_folder, module_key, clock)
