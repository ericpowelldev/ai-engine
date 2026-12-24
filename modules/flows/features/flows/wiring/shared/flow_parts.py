"""Connectors of the parts that show the flows, handed while at least one flow is routed: two parts of the orientation report, from the texts that the content steps finished, and one of the status line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part
from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line
from lib.sessions.flow import DEFAULT_FLOW

from .flow_skills import flow_skill_name, flows_in_name_order

# CONSTANTS ---------------------------------------------------------------- #

# The part that lists the flows, and the part that names the session's flow.
FLOWS_PART_NAME = "flows"
FLOW_PART_NAME = "flow"
FLOW_LIST_LINE = "{flows}. Each is the skill `{skill}`, which says what it is for. The skill `{default_skill}` is for the default flow."

# The script of this module that prints the session's flow, and its option that prints the flow's group of the status line.
CURRENT_SCRIPT = "current"
STATUS_LINE_OPTION = "--status-line"

# CORE - CONNECTORS ---------------------------------------------------------------- #


def hand_orientation_parts(context) -> None:
    """Hand the line that names the flows, the form of their skills' names, and the skill of the default flow, and the script that prints the session's flow."""
    flows = flows_in_name_order(context.texts.content)
    if flows:
        text = FLOW_LIST_LINE.format(flows=", ".join(entry.name for entry in flows), skill=flow_skill_name("<name>"), default_skill=flow_skill_name(DEFAULT_FLOW))
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(FLOWS_PART_NAME, text))
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(FLOW_PART_NAME, context.module_folder, CURRENT_SCRIPT))


def hand_status_line_part(context) -> None:
    """Hand the command that prints the group of the session's flow or of the starting flow."""
    if flows_in_name_order(context.content):
        command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, CURRENT_SCRIPT, [STATUS_LINE_OPTION])
        context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(FLOW_PART_NAME, command))
