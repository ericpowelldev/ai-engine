"""Hand connector: each routed flow is handed as a procedure whose texts the content steps know as the flow's README, each of its guides as a procedure (`by_name`, `manual`) or a piece loaded on demand (`auto`), and the flows as two parts of the orientation report, every pointer to a document of the flow written as its path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from baseline.content.entry import Entry
from baseline.content.steps import document_text_name
from lib.documents.guide_form import STARTED_BY_OF_TRIGGER, TRIGGER_AUTO, brand_keys_of
from lib.documents.pointers import rewrite_pointers
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part
from lib.forms.procedure import PROCEDURE, build_procedure
from lib.runs.runs import run_line

from .flow_documents import END_FILE, README_DOCUMENT, START_FILE, pointers_of
from .flow_selection import CONTENT_TYPE, flow_procedure_name, flows_in_name_order, guide_name, handed_guides

# CONSTANTS ---------------------------------------------------------------- #

# The scripts of this module that the texts name.
SELECT_SCRIPT = "select"
CURRENT_SCRIPT = "current"

FLOWS_PART_NAME = "flows"
FLOW_PART_NAME = "flow"

SELECTION_LINE = "Start this procedure only when the architect selects this flow, or when the line `Flow:` of the orientation report names it."
KEEP_LINE = "Once this flow is selected, keep it for the session with `{command}`."
START_LINE = "After this flow is selected, read and follow `{path}` first."
END_LINE = "Before a session of this flow closes, read and follow `{path}`."
FLOW_LIST_LINE = "- {flow}: {description} (the procedure `{procedure}`)"
# The last line of a flow's procedure.
WINS_LINE = "This flow wins over every other piece of content where they differ."

# HELPERS ---------------------------------------------------------------- #


def keep_line(context, entry: Entry) -> str:
    """Give the line that tells the agent to keep a flow for the session once it is selected."""
    return KEEP_LINE.format(command=run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, SELECT_SCRIPT, [entry.name]))


def flow_body(context, entry: Entry, pointers: Dict[str, str]) -> str:
    """Build the body of a flow's procedure: the README, then when to start it, how to keep it, its start and end documents when it has them, and last the line that the flow wins over every other piece of content."""
    parts = [rewrite_pointers(entry.fields["readme"], pointers).strip(), SELECTION_LINE, keep_line(context, entry)]
    if START_FILE in pointers:
        parts.append(START_LINE.format(path=pointers[START_FILE]))
    if END_FILE in pointers:
        parts.append(END_LINE.format(path=pointers[END_FILE]))
    parts.append(WINS_LINE)
    return "\n\n".join(part for part in parts if part)


def flow_procedure(context, entry: Entry, pointers: Dict[str, str]) -> dict:
    """Build the handed procedure of a flow, with the groups of keys per brand of its README, as brought by the module of the flow, its texts known to the content steps as the flow's README."""
    fields = entry.fields
    return build_procedure(
        flow_procedure_name(entry),
        fields["description"],
        None,
        flow_body(context, entry, pointers),
        None,
        brand_keys_of(fields["wiring"]),
        str(context.places.module_folders[entry.module]),
        text_name=document_text_name(entry.name, README_DOCUMENT),
    )


def guide_body(context, entry: Entry, guide: dict, pointers: Dict[str, str]) -> str:
    """Build the body of a guide of a flow: its text with its pointers rewritten, then the line that keeps the flow."""
    return "\n\n".join([rewrite_pointers(guide["body"], pointers).strip(), keep_line(context, entry)])


def guide_form(context, entry: Entry, guide: dict, pointers: Dict[str, str]) -> tuple:
    """Build the handed form of a guide of a flow, as brought by the module of the flow: a procedure for a guide started by name or by the architect, else a piece loaded on demand."""
    name = guide_name(entry, guide)
    body = guide_body(context, entry, guide, pointers)
    input_hint = guide["input"] or None
    brand_keys = brand_keys_of(guide["wiring"])
    if guide["trigger"] == TRIGGER_AUTO:
        return ON_DEMAND_PIECE, build_on_demand_piece(name, CONTENT_TYPE, body, guide["description"], [], input_hint, brand_keys, str(context.places.module_folders[entry.module]))
    return PROCEDURE, build_procedure(name, guide["description"], STARTED_BY_OF_TRIGGER[guide["trigger"]], body, input_hint, brand_keys, str(context.places.module_folders[entry.module]))


def orientation_parts(context, flows: List[Entry]) -> List[dict]:
    """Build the two parts of the orientation report: the text that lists each flow with its description and its procedure, and the script that prints the session's flow."""
    text = "\n".join(FLOW_LIST_LINE.format(flow=entry.name, description=entry.fields["description"], procedure=flow_procedure_name(entry)) for entry in flows)
    return [build_text_part(FLOWS_PART_NAME, text), build_script_part(FLOW_PART_NAME, context.module_folder, CURRENT_SCRIPT)]


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_flows(context) -> None:
    """Hand each routed flow and the guides of it that go to the main session, in name order, then the parts of the orientation report while at least one flow is routed."""
    flows = flows_in_name_order(context.content.get(CONTENT_TYPE, ()))
    wired_folder = Path(context.writer.wired_folder)
    for entry in flows:
        pointers = pointers_of(entry, wired_folder)
        context.handoffs.hand(PROCEDURE, flow_procedure(context, entry, pointers))
        for guide in handed_guides(entry, context.brand, context.platform):
            context.handoffs.hand(*guide_form(context, entry, guide, pointers))
    if flows:
        for part in orientation_parts(context, flows):
            context.handoffs.hand(ORIENTATION_REPORT_PART, part)
