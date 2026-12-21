"""Hand connector: each routed flow is handed as a procedure, each of its guides as a procedure (`by_name`, `manual`) or a piece loaded on demand (`auto`), and the flows as two parts of the orientation report, every pointer to a document of the flow written as its path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from baseline.content.entry import Entry
from lib.documents.pointers import rewrite_pointers
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part
from lib.forms.procedure import PROCEDURE, STARTED_BY_BOTH, STARTED_BY_USER, build_procedure
from lib.runs.runs import run_line

from .flow_documents import END_FILE, START_FILE, pointers_of
from .flow_selection import CONTENT_TYPE, brand_keys_of, flow_procedure_name, guide_name, handed_guides, main_flows

# CONSTANTS ---------------------------------------------------------------- #

TRIGGER_AUTO = "auto"

# Who may start the procedure of a guide, by the guide's trigger.
STARTED_BY_OF_TRIGGER = {"by_name": STARTED_BY_BOTH, "manual": STARTED_BY_USER}

# The scripts of this module that the texts name, and the option of `select` that keeps the default behavior.
SELECT_SCRIPT = "select"
CURRENT_SCRIPT = "current"
DEFAULT_OPTION = "--default"

FLOWS_PART_NAME = "flows"
FLOW_PART_NAME = "flow"

SELECTION_LINE = "Start this procedure only when the architect selects this flow, or when the line `Flow:` of the orientation report names it."
KEEP_LINE = "Once this flow is selected, keep it for the session with `{command}`."
START_LINE = "After this flow is selected, read and follow `{path}` first."
END_LINE = "Before a session of this flow closes, read and follow `{path}`."
FLOW_LIST_LINE = "- {flow}: {description} (the procedure `{procedure}`)"
QUESTION_LINE = (
    "Only when the first prompt names no flow and the line `Flow:` of this report says that no flow is selected, "
    "ask the architect once which flow to work in, or whether to work with the default behavior, "
    "and start the procedure of the chosen flow. "
    "When the line names a flow or says that the default behavior was chosen, ask nothing."
)
DEFAULT_LINE = "When the architect chooses the default behavior, keep it for the session with `{command}`."

# HELPERS ---------------------------------------------------------------- #


def keep_line(context, entry: Entry) -> str:
    """Give the line that tells the agent to keep a flow for the session once it is selected."""
    return KEEP_LINE.format(command=run_line(context.places.engine_root, context.writer.wired_folder, context.module, SELECT_SCRIPT, [entry.name]))


def flow_body(context, entry: Entry, pointers: Dict[str, str]) -> str:
    """Build the body of a flow's procedure: the README, then when to start it, how to keep it, and its start and end documents when it has them."""
    parts = [rewrite_pointers(entry.fields["readme"], pointers).strip(), SELECTION_LINE, keep_line(context, entry)]
    if START_FILE in pointers:
        parts.append(START_LINE.format(path=pointers[START_FILE]))
    if END_FILE in pointers:
        parts.append(END_LINE.format(path=pointers[END_FILE]))
    return "\n\n".join(part for part in parts if part)


def flow_procedure(context, entry: Entry, pointers: Dict[str, str]) -> dict:
    """Build the handed procedure of a flow, with the groups of keys per brand of its README, as brought by the module of the flow."""
    fields = entry.fields
    return build_procedure(flow_procedure_name(entry), fields["description"], STARTED_BY_BOTH, flow_body(context, entry, pointers), None, brand_keys_of(fields["wiring"]), entry.module)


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
        return ON_DEMAND_PIECE, build_on_demand_piece(name, CONTENT_TYPE, body, guide["description"], [], input_hint, brand_keys, entry.module)
    return PROCEDURE, build_procedure(name, guide["description"], STARTED_BY_OF_TRIGGER[guide["trigger"]], body, input_hint, brand_keys, entry.module)


def orientation_parts(context, flows: List[Entry]) -> List[dict]:
    """Build the two parts of the orientation report: the text that lists the flows and asks for one, and the script that prints the session's flow."""
    lines = [FLOW_LIST_LINE.format(flow=entry.name, description=entry.fields["description"], procedure=flow_procedure_name(entry)) for entry in flows]
    default_command = run_line(context.places.engine_root, context.writer.wired_folder, context.module, SELECT_SCRIPT, [DEFAULT_OPTION])
    text = "\n".join([*lines, "", QUESTION_LINE, DEFAULT_LINE.format(command=default_command)])
    return [build_text_part(FLOWS_PART_NAME, text), build_script_part(FLOW_PART_NAME, context.module, CURRENT_SCRIPT)]


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_flows(context) -> None:
    """Hand each routed flow and the guides of it that go to the main session, in name order, then the parts of the orientation report while at least one flow is routed."""
    flows = main_flows(context.content.get(CONTENT_TYPE, ()))
    wired_folder = Path(context.writer.wired_folder)
    for entry in flows:
        pointers = pointers_of(entry, wired_folder)
        context.handoffs.hand(PROCEDURE, flow_procedure(context, entry, pointers))
        for guide in handed_guides(entry, context.brand, context.platform):
            context.handoffs.hand(*guide_form(context, entry, guide, pointers))
    if flows:
        for part in orientation_parts(context, flows):
            context.handoffs.hand(ORIENTATION_REPORT_PART, part)
