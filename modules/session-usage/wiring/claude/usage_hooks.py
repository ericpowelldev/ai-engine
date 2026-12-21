"""Read connector: hands to Claude's settings file the hooks that run the collector when a turn ends, when a subagent ends, and when the session ends, when a transcript reader is handed for the brand.

The Stop and SubagentStop hooks run in the background. The SessionEnd hook does not: a session in print mode kills a background hook that still runs when it ends, so the SessionEnd hook is what puts the last turn in the ledger, and the session waits for it within its timeout.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List

from lib.forms.transcript_reader import transcript_reader_for
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

# This module's script, by its name in its `module.json`.
COLLECT_SCRIPT = "collect"

BACKGROUND_EVENTS = ("Stop", "SubagentStop")
SESSION_END_EVENT = "SessionEnd"
HOOK_TIMEOUT_SECONDS = 60
SESSION_END_TIMEOUT_SECONDS = 10
# How long a run waits for the ledger's lock. The SessionEnd wait stays well under its hook's timeout.
LOCK_WAIT_SECONDS = 30
SESSION_END_LOCK_WAIT_SECONDS = 3

# HELPERS ---------------------------------------------------------------- #


def collect_command(context, lock_wait_seconds: int) -> str:
    """Give the command that runs the collector for this wired folder, with its wait for the lock."""
    wired_folder = str(context.writer.wired_folder)
    return run_line(context.places.engine_root, wired_folder, context.module, COLLECT_SCRIPT, [wired_folder, str(lock_wait_seconds)])


def usage_hooks(context) -> Dict[str, List[dict]]:
    """Build the hooks by event: a background hook on each turn and subagent event, and a waited-for hook on the session's end."""
    command = collect_command(context, LOCK_WAIT_SECONDS)
    hooks = {event: [{"hooks": [{"type": "command", "command": command, "async": True, "timeout": HOOK_TIMEOUT_SECONDS}]}] for event in BACKGROUND_EVENTS}
    session_end_command = collect_command(context, SESSION_END_LOCK_WAIT_SECONDS)
    hooks[SESSION_END_EVENT] = [{"hooks": [{"type": "command", "command": session_end_command, "timeout": SESSION_END_TIMEOUT_SECONDS}]}]
    return hooks


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_usage_hooks(context) -> None:
    """Hand the hooks of the collector when a transcript reader is handed for the brand. The shared connector reports a missing one."""
    reader, _problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": usage_hooks(context)}})
