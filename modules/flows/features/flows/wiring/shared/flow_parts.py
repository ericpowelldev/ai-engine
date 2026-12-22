"""Connectors of the parts that show the flows, handed while at least one flow is routed: two parts of the orientation report, from the texts that the content steps finished, and one of the status line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part
from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

from .flow_skills import flow_skill_name, flows_in_name_order

# CONSTANTS ---------------------------------------------------------------- #

# The part that lists the flows, and the part that names the session's flow.
FLOWS_PART_NAME = "flows"
FLOW_PART_NAME = "flow"
FLOW_LIST_LINE = "- {flow}: {description} (the skill `{skill}`)"

# The script of this module that prints the session's flow, and its option that prints only the flow's name.
CURRENT_SCRIPT = "current"
NAME_OPTION = "--name"

# CORE - CONNECTORS ---------------------------------------------------------------- #


def hand_orientation_parts(context) -> None:
    """Hand the text that lists each flow with its description and its skill, and the script that prints the session's flow."""
    flows = flows_in_name_order(context.texts.content)
    if flows:
        text = "\n".join(FLOW_LIST_LINE.format(flow=entry.name, description=entry.fields["description"], skill=flow_skill_name(entry.name)) for entry in flows)
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(FLOWS_PART_NAME, text))
        context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(FLOW_PART_NAME, context.module_folder, CURRENT_SCRIPT))


def hand_status_line_part(context) -> None:
    """Hand the command that prints the name of the session's flow or of the default flow, or nothing when no flow applies."""
    if flows_in_name_order(context.content):
        command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, CURRENT_SCRIPT, [NAME_OPTION])
        context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(FLOW_PART_NAME, command))
