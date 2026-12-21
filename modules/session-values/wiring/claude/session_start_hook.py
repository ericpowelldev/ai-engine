"""Hand connector: hands to Claude's settings file the hook at the start of a session, which runs this module's script `session-start`, and the rules that let the agent run the scripts `get` and `set` with no permission prompt."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List

from lib.runs.runs import double_quoted_run_line, run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

SESSION_START_EVENT = "SessionStart"
HOOK_TIMEOUT_SECONDS = 10

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"
VALUE_SCRIPTS = ("get", "set")

# HELPERS ---------------------------------------------------------------- #


def session_start_hook(engine_root: str, wired_folder: str, entry_name: str, state_folder: str) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start` of the wired folder with the state folder."""
    command = run_line(engine_root, wired_folder, entry_name, SESSION_START_SCRIPT, [state_folder])
    return {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}


def value_allow_rules(engine_root: str, wired_folder: str, entry_name: str) -> List[str]:
    """Build the allow rules of the scripts `get` and `set`, alone and with any arguments, with the paths as a shell quotes them and in double quotes."""
    rules: List[str] = []
    for script in VALUE_SCRIPTS:
        lines = (run_line(engine_root, wired_folder, entry_name, script), double_quoted_run_line(engine_root, wired_folder, entry_name, script))
        for line in dict.fromkeys(lines):
            rules += [f"Bash({line})", f"Bash({line} *)"]
    return rules


def session_values_settings(engine_root: str, wired_folder: str, entry_name: str, state_folder: str) -> dict:
    """Build the settings entry of this module: the hook at a session's start and the allow rules of the value scripts."""
    return {
        "hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, wired_folder, entry_name, state_folder)]},
        "permissions": {"allow": value_allow_rules(engine_root, wired_folder, entry_name)},
    }


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of this module, built from the session's places, the run's wired folder, and the module's entry name."""
    places = context.places
    settings = session_values_settings(places.engine_root, str(context.writer.wired_folder), context.module, places.state_folder)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})
