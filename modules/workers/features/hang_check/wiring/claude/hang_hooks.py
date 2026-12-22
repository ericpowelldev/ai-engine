"""Read connector: writes the hang check watcher's settings file and hands to Claude's settings file the hooks that run the watcher through the wake adapter handed under `claude_wake`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from lib.sessions.watchers import watcher_handler_for

from ... import hang_settings

# CONSTANTS ---------------------------------------------------------------- #

# The handoffs of Claude's wiring: the settings entries that its settings file reads, and the command and handler of its wake adapter.
SETTINGS_HANDOFF = "claude_settings"
WAKE_HANDOFF = "claude_wake"

# The events whose input tells of the session's process, its subagents, and its background tasks.
HOOK_EVENTS = ("SessionStart", "Stop", "SubagentStart", "SubagentStop")
WATCHER_FILE = Path(__file__).resolve().with_name("hang_watcher.py")
WHAT = "hang check"

# HELPERS ---------------------------------------------------------------- #


def hang_hooks(handler: dict) -> Dict[str, List[dict]]:
    """Build one entry of the handler for each event that the watcher keeps."""
    return {event: [{"hooks": [dict(handler)]}] for event in HOOK_EVENTS}


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_hang_hooks(context) -> None:
    """Write the watcher's settings file and hand the hooks of its events, when the options, the transcript reader, and the wake adapter allow it."""
    handler = watcher_handler_for(context, WAKE_HANDOFF, WATCHER_FILE, hang_settings.OPTION_CHECKS, hang_settings.SETTINGS_FILE_NAME, WHAT, hang_settings.OPTION_GROUP)
    if handler is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": hang_hooks(handler)}})
