"""Hand connector: hands the status line the part `usage`, whose command reads Claude's status line input and prints the context and the rate limits."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "usage"
# This module's script, by its name in its `module.json`.
STATUS_LINE_SCRIPT = "status-line"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_usage_part(context) -> None:
    """Hand the part, whose command starts this module's script of the wired folder."""
    command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, STATUS_LINE_SCRIPT)
    context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(PART_NAME, command))
