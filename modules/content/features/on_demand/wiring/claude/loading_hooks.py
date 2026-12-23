"""Hand connector: hands to Claude's settings file the hooks of loading on demand that the options call for: the line added to each prompt, the loaded log of the skills and commands a session loads with its clearing at a session's start, and the guard of file writes."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path
from typing import Dict, List, Optional, Sequence

from lib.runs.runs import event_run_line

from ..shared.loading_files import GUARD, GUARD_FILE_NAME, LOADED_LOG, LOADED_LOG_KEEP_DAYS, PROMPT_LINE, PROMPT_LINE_FILE_NAME, loading_options

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

HOOK_TIMEOUT_SECONDS = 10

# Claude's events, and the matchers of the tools they watch.
PROMPT_EVENT = "UserPromptSubmit"
SESSION_START_EVENT = "SessionStart"
TOOL_DONE_EVENT = "PostToolUse"
TOOL_START_EVENT = "PreToolUse"
COMMAND_EVENT = "UserPromptExpansion"
SKILL_MATCHER = "Skill"
WRITE_MATCHER = "Write|Edit|MultiEdit|NotebookEdit"

# This module's scripts, by their names in its `module.json`.
GUARD_SCRIPT = "guard"
LOADED_LOG_SCRIPT = "loaded-log"
PROMPT_LINE_SCRIPT = "prompt-line"
SESSION_START_SCRIPT = "session-start"

# HELPERS ---------------------------------------------------------------- #


def _hook(command: str, matcher: Optional[str] = None) -> dict:
    """Build one hook entry that runs a command, with the matcher of its tools when it has one."""
    entry: dict = {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}
    if matcher:
        entry = {"matcher": matcher, **entry}
    return entry


# CORE - HOOKS ---------------------------------------------------------------- #


def loading_hooks(options: dict, engine_root: str, wired_module_folder: str, module_folder: str, sessions_folder: str, wired_folder: str) -> Dict[str, List[dict]]:
    """Build the hooks of loading on demand, by event, that the options in effect call for, each running a script of this module of the wired folder through the entry script from the module's folder, with its files in the module's folder of the wired folder."""

    def command(script: str, arguments: Sequence[str]) -> str:
        """Build the line that runs one of this module's scripts of the wired folder and never fails the event."""
        return event_run_line(engine_root, wired_folder, module_folder, script, arguments)

    hooks: Dict[str, List[dict]] = {}
    if options[PROMPT_LINE]:
        hooks[PROMPT_EVENT] = [_hook(command(PROMPT_LINE_SCRIPT, [str(Path(wired_folder) / wired_module_folder / PROMPT_LINE_FILE_NAME)]))]
    if options[LOADED_LOG]:
        hooks[SESSION_START_EVENT] = [_hook(command(SESSION_START_SCRIPT, [sessions_folder, str(options[LOADED_LOG_KEEP_DAYS])]))]
        hooks[TOOL_DONE_EVENT] = [_hook(command(LOADED_LOG_SCRIPT, [sessions_folder]), SKILL_MATCHER)]
        hooks[COMMAND_EVENT] = [_hook(command(LOADED_LOG_SCRIPT, [sessions_folder]))]
    if options[GUARD]:
        hooks[TOOL_START_EVENT] = [_hook(command(GUARD_SCRIPT, [sessions_folder, str(Path(wired_folder) / wired_module_folder / GUARD_FILE_NAME)]), WRITE_MATCHER)]
    return hooks


# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_loading_hooks(context) -> None:
    """Hand the settings entry of the hooks of loading on demand, when the options call for any."""
    places = context.places
    hooks = loading_hooks(loading_options(context), places.engine_root, places.wired_module_folder(context.module_key), context.module_folder, places.sessions_folder, str(context.writer.wired_folder))
    if hooks:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": hooks}})
