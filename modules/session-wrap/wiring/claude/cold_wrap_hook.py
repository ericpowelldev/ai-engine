"""Read connector: writes the cold wrap watcher's settings file and hands to Claude's settings file the hook at each prompt that runs the watcher through the wake adapter handed under `claude_wake`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from lib.files.python_file import load_python_file
from lib.sessions.watchers import last_handed_wake, report_missing_wake, watcher_handler, write_watcher_settings

# CONSTANTS ---------------------------------------------------------------- #

# The handoffs of Claude's wiring: the settings entries that its settings file reads, and the command and handler of its wake adapter.
SETTINGS_HANDOFF = "claude_settings"
WAKE_HANDOFF = "claude_wake"

PROMPT_EVENT = "UserPromptSubmit"
WATCHER_FILE = Path(__file__).resolve().with_name("cold_wrap_watcher.py")
SETTINGS_MODULE_FILE = Path(__file__).resolve().parents[2] / "utils" / "cold_wrap" / "cold_wrap_settings.py"
WHAT = "cold wrap"

# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_cold_wrap_hook(context) -> None:
    """Write the watcher's settings file and hand the hook at each prompt, when the options, the transcript reader, and the wake adapter allow it."""
    form = load_python_file(SETTINGS_MODULE_FILE, "session_wrap_cold_wrap_settings")
    wake = last_handed_wake(context.handoffs, WAKE_HANDOFF)
    if wake is None:
        report_missing_wake(context, WAKE_HANDOFF, WHAT)
    settings = write_watcher_settings(context, form.OPTION_CHECKS, form.SETTINGS_FILE_NAME, WHAT)
    if wake is None or settings is None:
        return
    handler = watcher_handler(wake, WATCHER_FILE, Path(context.writer.wired_folder), context.module_key, settings[form.GIVE_UP_SECONDS])
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": {PROMPT_EVENT: [{"hooks": [handler]}]}}})
