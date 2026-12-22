"""Hand connector: hands the group `limits` as a part for the status line, whose command runs this module's script `limits-line`."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "limits"
# This module's script, by its name in its `module.json`.
LIMITS_SCRIPT = "limits-line"

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_limits_part(context) -> None:
    """Hand the part, whose command starts the script of the wired folder."""
    command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, LIMITS_SCRIPT)
    context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(PART_NAME, command))
