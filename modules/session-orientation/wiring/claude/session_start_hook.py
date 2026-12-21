"""Hand connector: hands to Claude's settings file the hook at the start of a session, which prints the orientation report, with the rules that let the agent run the script `report` with no permission prompt, and hands the name of the instruction file of a project for Claude."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List

from lib.runs.runs import double_quoted_run_line, run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

# The handoff of this module's shared wiring that names each instruction file of a project.
INSTRUCTION_FILES_HANDOFF = "instruction_files"
INSTRUCTION_FILE_NAME = "CLAUDE.md"

SESSION_START_EVENT = "SessionStart"
# The wiring may run again inside this hook, so its time limit leaves room for a whole wiring run.
HOOK_TIMEOUT_SECONDS = 60

# This module's scripts, by their names in its `module.json`.
SESSION_START_SCRIPT = "session-start"
REPORT_SCRIPT = "report"

# HELPERS ---------------------------------------------------------------- #


def session_start_hook(engine_root: str, entry_name: str, wired_folder: str) -> dict:
    """Build the hook entry of the event at a session's start, for every way a session starts, that runs the script `session-start` with the wired folder."""
    command = run_line(engine_root, wired_folder, entry_name, SESSION_START_SCRIPT, [wired_folder])
    return {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}


def report_allow_rules(engine_root: str, wired_folder: str, entry_name: str) -> List[str]:
    """Build the allow rules of the script `report`, alone and with any arguments, with the paths as a shell quotes them and in double quotes."""
    lines = (run_line(engine_root, wired_folder, entry_name, REPORT_SCRIPT), double_quoted_run_line(engine_root, wired_folder, entry_name, REPORT_SCRIPT))
    rules: List[str] = []
    for line in dict.fromkeys(lines):
        rules += [f"Bash({line})", f"Bash({line} *)"]
    return rules


def orientation_settings(engine_root: str, entry_name: str, wired_folder: str) -> dict:
    """Build the settings entry of this module: the hook at a session's start and the allow rules of the script `report`."""
    return {
        "hooks": {SESSION_START_EVENT: [session_start_hook(engine_root, entry_name, wired_folder)]},
        "permissions": {"allow": report_allow_rules(engine_root, wired_folder, entry_name)},
    }


# CORE - HAND CONNECTORS ---------------------------------------------------------------- #


def hand_session_start(context) -> None:
    """Hand the settings entry of this module, built from the session's places, the wired folder of the run, and the module's entry name."""
    settings = orientation_settings(context.places.engine_root, context.module, str(context.writer.wired_folder))
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": settings})


def hand_instruction_files(context) -> None:
    """Hand the name of the instruction file that Claude reads at the root of a project."""
    context.handoffs.hand(INSTRUCTION_FILES_HANDOFF, {"name": INSTRUCTION_FILE_NAME})
