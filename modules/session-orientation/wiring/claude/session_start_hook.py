"""Hand connector: hands to Claude's settings file the hook at the start of a session, which prints the orientation report, and hands the name of the instruction file of a project for Claude."""

# IMPORTS ---------------------------------------------------------------- #

from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

# The handoff of this module's shared wiring that names each instruction file of a project.
INSTRUCTION_FILES_HANDOFF = "instruction_files"
INSTRUCTION_FILE_NAME = "CLAUDE.md"

SESSION_START_EVENT = "SessionStart"
# The hook runs every script part of the report, so its time limit leaves room for all of them.
HOOK_TIMEOUT_SECONDS = 60

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"

# HELPERS ---------------------------------------------------------------- #


def session_start_hook(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start`."""
    command = run_line(engine_root, wired_folder, module_folder, SESSION_START_SCRIPT)
    return {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}


def orientation_settings(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the settings entry of this module: the hook at a session's start."""
    return {"hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, wired_folder, module_folder)]}}


# CORE - HAND CONNECTORS ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of this module, built from the session's places, the wired folder of the run, and the module's folder."""
    settings = orientation_settings(context.places.engine_root, str(context.writer.wired_folder), context.module_folder)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})


def hand_instruction_files(context) -> None:
    """Hand the name of the instruction file that Claude reads at the root of a project."""
    context.handoffs.hand(INSTRUCTION_FILES_HANDOFF, {"name": INSTRUCTION_FILE_NAME})
