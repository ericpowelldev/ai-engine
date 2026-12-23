"""The idle wrap's watcher file for Claude, which the wake adapter loads and calls on the input of the hook at each prompt.

It reads the session's identifier and the path of its transcript from the hook's input, and runs the module's watcher on them.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional

from lib.forms.handed import text_of
from lib.sessions.watching import Clock

from ... import idle_wrap

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def watch(event: dict, wired_folder: Path, module_key: str, clock: Clock) -> Optional[str]:
    """Watch the session of the hook's input with the settings of the module, and give the wake message, or None."""
    return idle_wrap.watch_session(text_of(event, "session_id"), text_of(event, "transcript_path"), wired_folder, module_key, clock)
