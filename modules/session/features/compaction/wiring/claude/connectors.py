"""Connectors file of the feature `compaction` for Claude: the hand connector of the hook before a compaction, which runs this module's script `summary-instructions`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.runs.runs import event_run_line

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>}`.
SETTINGS_HANDOFF = "claude_settings"

PRE_COMPACT_EVENT = "PreCompact"
# The script only prints a fixed text, so the limit leaves room for a slow start of Python.
TIMEOUT_SECONDS = 10

# This module's script, by its name in its `module.json`.
SUMMARY_SCRIPT = "summary-instructions"

# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def pre_compact_hook(engine_root: str, wired_folder: str, module_folder: str) -> dict:
    """Build the hook entry of the event before a compaction, with no matcher so that it runs for every compaction."""
    command = event_run_line(engine_root, wired_folder, module_folder, SUMMARY_SCRIPT)
    return {"hooks": [{"type": "command", "command": command, "timeout": TIMEOUT_SECONDS}]}


def hand_pre_compact(context) -> None:
    """Hand the settings entry of the hook before a compaction."""
    hook = pre_compact_hook(context.places.engine_root, str(context.writer.wired_folder), context.module_folder)
    context.handoffs.hand(SETTINGS_HANDOFF, {"settings": {"hooks": {PRE_COMPACT_EVENT: [hook]}}})


# CORE - HAND CONNECTORS ---------------------------------------------------------------- #

HAND = [hand_pre_compact]
"""Hand connector: hands to Claude's settings file the hook before a compaction."""
