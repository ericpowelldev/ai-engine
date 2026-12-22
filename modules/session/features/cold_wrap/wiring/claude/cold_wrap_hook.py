"""Read connector: writes the cold wrap watcher's settings file and hands to Claude's settings file the hook at each prompt that runs the watcher through the wake adapter handed under `claude_wake`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from lib.sessions.watchers import watcher_handler_for

from ... import cold_wrap_settings

# CONSTANTS ---------------------------------------------------------------- #

# The handoffs of Claude's wiring: the settings entries that its settings file reads, and the command and handler of its wake adapter.
SETTINGS_HANDOFF = "claude_settings"
WAKE_HANDOFF = "claude_wake"

PROMPT_EVENT = "UserPromptSubmit"
WATCHER_FILE = Path(__file__).resolve().with_name("cold_wrap_watcher.py")
WHAT = "cold wrap"

# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_cold_wrap_hook(context) -> None:
    """Write the watcher's settings file and hand the hook at each prompt, when the options, the transcript reader, and the wake adapter allow it."""
    handler = watcher_handler_for(context, WAKE_HANDOFF, WATCHER_FILE, cold_wrap_settings.OPTION_CHECKS, cold_wrap_settings.SETTINGS_FILE_NAME, WHAT, cold_wrap_settings.OPTION_GROUP)
    if handler is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": {PROMPT_EVENT: [{"hooks": [handler]}]}}})
