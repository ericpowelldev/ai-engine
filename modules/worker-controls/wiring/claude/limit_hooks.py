"""Read connector: hands to Claude's settings file the hooks of the limits that are on: the guard on the tools that start a subagent, the soft token limit after each tool call, and the turn limit before each, the last two only with a transcript reader for the brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List

from lib.forms.transcript_reader import transcript_reader_for
from lib.runs.runs import run_line

from ..shared.limits_settings_file import LIMIT_SETTINGS

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

# This module's scripts, by their names in its `module.json`.
GUARD_SCRIPT = "guard"
TOKEN_LIMIT_SCRIPT = "token-limit"
TURN_LIMIT_SCRIPT = "turn-limit"

# The tools of Claude that start a subagent.
LAUNCH_MATCHER = "Agent|Task"
BEFORE_TOOL_EVENT = "PreToolUse"
AFTER_TOOL_EVENTS = ("PostToolUse", "PostToolUseFailure")
HOOK_TIMEOUT_SECONDS = 10

# HELPERS ---------------------------------------------------------------- #


def hook_group(command: str, matcher: str = "") -> Dict[str, Any]:
    """Build one group of hooks that runs a command, with a matcher when it acts on some tools only."""
    group: Dict[str, Any] = {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}
    if matcher:
        group["matcher"] = matcher
    return group


def limit_hooks(context, options: dict, with_reader: bool) -> Dict[str, List[dict]]:
    """Build the hooks of each limit that is on, by event: the guard when its option is true, and with a reader the soft token limit and, when a tier has one, the turn limit."""
    engine_root, module_folder, wired_folder = context.places.engine_root, context.module_folder, str(context.writer.wired_folder)
    hooks: Dict[str, List[dict]] = {}
    if options[LIMIT_SETTINGS.GUARD_OPTION]:
        hooks.setdefault(BEFORE_TOOL_EVENT, []).append(hook_group(run_line(engine_root, wired_folder, module_folder, GUARD_SCRIPT), LAUNCH_MATCHER))
    if not with_reader:
        return hooks
    if LIMIT_SETTINGS.has_turn_limit(options):
        hooks.setdefault(BEFORE_TOOL_EVENT, []).append(hook_group(run_line(engine_root, wired_folder, module_folder, TURN_LIMIT_SCRIPT)))
    for event in AFTER_TOOL_EVENTS:
        hooks[event] = [hook_group(run_line(engine_root, wired_folder, module_folder, TOKEN_LIMIT_SCRIPT))]
    return hooks


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_limit_hooks(context) -> None:
    """Hand the hooks of the limits that are on, from the options with a default for each of the wrong form. The shared connector reports each problem."""
    options = LIMIT_SETTINGS.checked_options(context.options, context.option_defaults).values
    reader, _problem = transcript_reader_for(context.handoffs, context.brand)
    hooks = limit_hooks(context, options, reader is not None)
    if hooks:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": hooks}})
