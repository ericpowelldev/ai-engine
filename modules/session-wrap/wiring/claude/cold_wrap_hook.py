"""Read connector: writes the cold wrap watcher's settings file and hands to Claude's settings file the hook at each prompt that runs the watcher through the wake adapter handed under `claude_wake`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import math
import shlex
from pathlib import Path
from typing import Optional

from ..shared.watcher_settings import report, write_watcher_settings

# CONSTANTS ---------------------------------------------------------------- #

# The handoffs of Claude's wiring: the settings entries that its settings file reads, and the command and handler of its wake adapter.
SETTINGS_HANDOFF = "claude_settings"
WAKE_HANDOFF = "claude_wake"

PROMPT_EVENT = "UserPromptSubmit"
WATCHER_FILE = Path(__file__).resolve().with_name("cold_wrap_watcher.py")
# Claude stops a background handler at its timeout, which is set this far above the watcher's own end.
TIMEOUT_MARGIN_SECONDS = 60

# HELPERS ---------------------------------------------------------------- #


def handed_wake(context) -> Optional[dict]:
    """Give the last value handed under `claude_wake` that holds a command and a handler, or None after reporting that none does."""
    for value in reversed(context.handoffs.get(WAKE_HANDOFF) or []):
        if isinstance(value, dict) and isinstance(value.get("command"), str) and value["command"] and isinstance(value.get("handler"), dict):
            return value
    report(context, f"no loaded module hands {WAKE_HANDOFF} with a command and a handler, so no cold wrap is wired")
    return None


def watcher_handler(wake: dict, wired_folder: Path, entry_name: str, give_up_seconds: float) -> dict:
    """Build the hook handler that runs the watcher through the wake adapter for the module's entry name, with a timeout above the watcher's longest run."""
    command = f"{wake['command']} {shlex.quote(str(WATCHER_FILE))} {shlex.quote(str(wired_folder))} {shlex.quote(entry_name)}"
    return dict(wake["handler"], command=command, timeout=math.ceil(give_up_seconds) + TIMEOUT_MARGIN_SECONDS)


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_cold_wrap_hook(context) -> None:
    """Write the watcher's settings file and hand the hook at each prompt, when the options, the transcript reader, and the wake adapter allow it."""
    wake = handed_wake(context)
    settings = write_watcher_settings(context)
    if wake is None or settings is None:
        return
    handler = watcher_handler(wake, Path(context.writer.wired_folder), context.module, settings["give_up_seconds"])
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": {PROMPT_EVENT: [{"hooks": [handler]}]}}})
