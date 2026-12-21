"""Running a watcher to its message. A watcher is a Python file with `watch(event, wired_folder, entry_name, clock)`, which gives a message or nothing. The entry name is the one of the module that wires the watcher."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType
from typing import Optional

from lib.files.python_file import load_python_file
from lib.sessions.watching import Clock

# CONSTANTS ---------------------------------------------------------------- #

WATCHER_MODULE_NAME = "engine_watcher"
WATCH_FUNCTION_NAME = "watch"

# CORE - WATCHER RUNS ---------------------------------------------------------------- #


def load_watcher(path: Path) -> ModuleType:
    """Load a watcher file as a module of its own, raising ImportError when it cannot be loaded."""
    return load_python_file(path, WATCHER_MODULE_NAME)


def run_watcher(path: Path, event_text: str, wired_folder: Path, entry_name: str, clock: Optional[Clock] = None) -> Optional[str]:
    """Run the watcher of a file on an event given as JSON text, for the module of the entry name, and give its message. A crash, an event that is not an object, and a message that is empty or not text all give None, so a broken watcher never disturbs a session."""
    try:
        event = json.loads(event_text)
        if not isinstance(event, dict):
            return None
        watch = getattr(load_watcher(Path(path)), WATCH_FUNCTION_NAME)
        message = watch(event, Path(wired_folder), entry_name, clock or Clock())
    except Exception:  # noqa: BLE001
        return None
    return message if isinstance(message, str) and message else None
