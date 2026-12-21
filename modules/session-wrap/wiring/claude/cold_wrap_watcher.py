"""The cold wrap's watcher file for Claude, which the wake adapter loads and calls on the input of the hook at each prompt.

It reads the session's identifier and the path of its transcript from the hook's input, and runs the module's neutral watcher on them.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from lib.sessions.watching import Clock, text_of

COLD_WRAP_FOLDER = str(Path(__file__).resolve().parents[2] / "utils" / "cold_wrap")
if COLD_WRAP_FOLDER not in sys.path:
    sys.path.insert(0, COLD_WRAP_FOLDER)

import cold_wrap  # noqa: E402

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch(event: dict, wired_folder: Path, entry_name: str, clock: Clock) -> Optional[str]:
    """Watch the session of the hook's input with the settings of the module's entry, and give the wake message, or None."""
    return cold_wrap.watch_session(text_of(event, "session_id"), text_of(event, "transcript_path"), wired_folder, entry_name, clock)
