"""Read connector: hands to Claude's settings file the hooks of the limits that are on: the guard before a call of a tool that starts a subagent, the check of a brief after such a call, the turn limit before every call, and the soft token limit after every call, the last two only with a transcript reader for the brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping

from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import read_options
from lib.runs.runs import event_run_line

from ... import limit_settings as LIMIT_SETTINGS
from .hook_answer import AFTER_TOOL_EVENTS, BEFORE_TOOL_EVENT, TOOL_RAN_EVENT

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

# This module's scripts, by their names in its `module.json`.
BRIEF_SCRIPT = "brief"
GUARD_SCRIPT = "guard"
LIMITS_SCRIPT = "limits"

# The tool of Claude that starts a subagent. Claude knows it by a second name too.
LAUNCH_TOOL = "Agent"
LAUNCH_MATCHER = f"{LAUNCH_TOOL}|Task"
HOOK_TIMEOUT_SECONDS = 10

# HELPERS ---------------------------------------------------------------- #


def hook_group(command: str, matcher: str = "") -> Dict[str, Any]:
    """Build one group of hooks that runs a command, with a matcher when it acts on some tools only."""
    group: Dict[str, Any] = {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT_SECONDS}]}
    if matcher:
        group["matcher"] = matcher
    return group


def limit_hooks(context, options: Mapping[str, bool], tiers: dict, with_reader: bool) -> Dict[str, List[dict]]:
    """Build the hooks of the limits, by event: the guard and the check of a brief when each is on, and with a reader the soft token limit and, when a tier has one, the turn limit."""
    engine_root, module_folder, wired_folder = context.places.engine_root, context.module_folder, str(context.writer.wired_folder)
    hooks: Dict[str, List[dict]] = {}
    if options[LIMIT_SETTINGS.GUARD_OPTION]:
        hooks.setdefault(BEFORE_TOOL_EVENT, []).append(hook_group(event_run_line(engine_root, wired_folder, module_folder, GUARD_SCRIPT), LAUNCH_MATCHER))
    if options[LIMIT_SETTINGS.BRIEF_OPTION]:
        hooks.setdefault(TOOL_RAN_EVENT, []).append(hook_group(event_run_line(engine_root, wired_folder, module_folder, BRIEF_SCRIPT), LAUNCH_MATCHER))
    if not with_reader:
        return hooks
    limits = event_run_line(engine_root, wired_folder, module_folder, LIMITS_SCRIPT)
    if LIMIT_SETTINGS.has_turn_limit(tiers):
        hooks.setdefault(BEFORE_TOOL_EVENT, []).append(hook_group(limits))
    for event in AFTER_TOOL_EVENTS:
        hooks.setdefault(event, []).append(hook_group(limits))
    return hooks


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_limit_hooks(context) -> None:
    """Hand the hooks of the limits, from the options and the tiers' limits, with a default for each of the wrong form. The shared connector reports each problem."""
    options = read_options(context, LIMIT_SETTINGS.OPTION_CHECKS, reports=False, group=LIMIT_SETTINGS.OPTION_GROUP)
    reader, _problem = transcript_reader_for(context.handoffs, context.brand)
    tiers = LIMIT_SETTINGS.read_tier_limits(context, reports=False)
    hooks = limit_hooks(context, options, tiers, reader is not None)
    if hooks:
        context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": hooks}})
