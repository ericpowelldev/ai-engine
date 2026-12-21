"""Connectors file of a fixture module that hands a part for the status line, whose command runs the module's script `gauge` through the engine's entry script."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

GROUP_NAME = "oven"

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_gauge(context) -> None:
    """Hand the part of the gauge."""
    context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(GROUP_NAME, run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, "gauge")))


HAND = [hand_gauge]
