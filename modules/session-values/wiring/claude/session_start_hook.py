"""Hand connector: hands to Claude's settings file the hook at the start of a session, which runs this module's script `session-start`."""

# IMPORTS ---------------------------------------------------------------- #

from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

SESSION_START_EVENT = "SessionStart"
HOOK_TIMEOUT_SECONDS = 10

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"

# HELPERS ---------------------------------------------------------------- #


def session_start_hook(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start` of the wired folder."""
    command = run_line(engine_root, wired_folder, module_folder, SESSION_START_SCRIPT)
    return {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}


def session_values_settings(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the settings entry of this module: the hook at a session's start."""
    return {"hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, wired_folder, module_folder)]}}


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of this module, built from the session's places, the run's wired folder, and the module's folder."""
    settings = session_values_settings(context.places.engine_root, str(context.writer.wired_folder), context.module_folder)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})
