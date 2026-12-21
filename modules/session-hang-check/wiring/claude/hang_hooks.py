"""Read connector: writes the hang check watcher's settings file and hands to Claude's settings file the hooks that run the watcher through the wake adapter handed under `claude_wake`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from lib.files.python_file import load_python_file
from lib.sessions.watchers import last_handed_wake, report_missing_wake, watcher_handler, write_watcher_settings

# CONSTANTS ---------------------------------------------------------------- #

# The handoffs of Claude's wiring: the settings entries that its settings file reads, and the command and handler of its wake adapter.
SETTINGS_HANDOFF = "claude_settings"
WAKE_HANDOFF = "claude_wake"

# The events whose input tells of the session's process, its subagents, and its background tasks.
HOOK_EVENTS = ("SessionStart", "Stop", "SubagentStart", "SubagentStop")
WATCHER_FILE = Path(__file__).resolve().with_name("hang_watcher.py")
SETTINGS_MODULE_FILE = Path(__file__).resolve().parents[2] / "utils" / "hang" / "hang_settings.py"
WHAT = "hang check"

# HELPERS ---------------------------------------------------------------- #


def hang_hooks(handler: dict) -> Dict[str, List[dict]]:
    """Build one entry of the handler for each event that the watcher keeps."""
    return {event: [{"hooks": [dict(handler)]}] for event in HOOK_EVENTS}


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_hang_hooks(context) -> None:
    """Write the watcher's settings file and hand the hooks of its events, when the options, the transcript reader, and the wake adapter allow it."""
    form = load_python_file(SETTINGS_MODULE_FILE, "session_hang_check_hang_settings")
    wake = last_handed_wake(context.handoffs, WAKE_HANDOFF)
    if wake is None:
        report_missing_wake(context, WAKE_HANDOFF, WHAT)
    settings = write_watcher_settings(context, form.OPTION_CHECKS, form.SETTINGS_FILE_NAME, WHAT)
    if wake is None or settings is None:
        return
    handler = watcher_handler(wake, WATCHER_FILE, Path(context.writer.wired_folder), context.module_key, settings[form.GIVE_UP_SECONDS])
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": hang_hooks(handler)}})
