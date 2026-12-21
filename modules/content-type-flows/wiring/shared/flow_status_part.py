"""Hand connector: while at least one flow is routed, hands the status line the part `flow`, whose command prints the name of the session's flow, or nothing when none is selected."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

from .flow_selection import CONTENT_TYPE, main_flows

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "flow"
# This module's script, by its name in its `module.json`, and its option that prints only the flow's name.
CURRENT_SCRIPT = "current"
NAME_OPTION = "--name"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_flow_status_part(context) -> None:
    """Hand the part, whose command starts this module's script `current` with the option that prints only the flow's name."""
    if not main_flows(context.content.get(CONTENT_TYPE, ())):
        return
    command = run_line(context.places.engine_root, context.writer.wired_folder, context.module, CURRENT_SCRIPT, [NAME_OPTION])
    context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(PART_NAME, command))
