"""Hand connector: each routed flow is handed as a skill whose texts the content steps know as the flow's README, and each of its skills under the flow's name and its own, its texts known by the text name `<flow>--<skill>`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from typing import List

from baseline.features.content.entry import Entry, for_role
from baseline.features.content.route import MAIN_ROLE, is_routed
from lib.documents.item import DOCUMENTS_FIELD, MARKDOWN_SUFFIX, SKILLS_FIELD, part_name
from lib.documents.routing import WIRING_KEY, brand_keys_of
from lib.documents.skill_item import handed_skill
from lib.forms.skill import SKILL, build_skill
from lib.runs.runs import run_line
from lib.sessions.flow import FLOWS_CONTENT_TYPE

from ...validate import END_DOCUMENT, START_DOCUMENT

# CONSTANTS ---------------------------------------------------------------- #

FLOW_SKILL_NAME = "flow-{flow}"
# The name of each skill of a flow.
OWN_SKILL_NAME = "{flow}-{skill}"

# The kinds that the flows state, by which their limits are named: the skill of a flow, each skill of a flow, and the copies of its start and end documents.
MAIN_KIND = "main"
STEP_KIND = "step"
START_KIND = START_DOCUMENT
END_KIND = END_DOCUMENT

# The part of the name `<flow>--README` that the content steps know the texts of a flow's skill by.
README_DOCUMENT = "README"
# The script of this module that keeps a flow.
SELECT_SCRIPT = "select"

SELECTION_LINE = "Start this skill only when the architect selects this flow, or when the line `Flow:` of the orientation report names it."
KEEP_LINE = "Once this flow is selected, keep it for the session with `{command}`."
START_LINE = "After this flow is selected, read and follow `{path}` first."
END_LINE = "Before a session of this flow closes, read and follow `{path}`."
# The last line of a flow's skill.
WINS_LINE = "This flow wins over every other piece of content where they differ."

# HELPERS ---------------------------------------------------------------- #


def flows_in_name_order(content) -> List[Entry]:
    """Give the flows of the routed content in name order. A flow goes to the main session, so each routed flow is handed."""
    return sorted(content.get(FLOWS_CONTENT_TYPE, ()), key=lambda entry: entry.name)


def flow_skill_name(flow: str) -> str:
    """Give the name of the skill of a flow."""
    return FLOW_SKILL_NAME.format(flow=flow)


def own_skill_name(flow: str, skill: str) -> str:
    """Give the name of one skill of a flow."""
    return OWN_SKILL_NAME.format(flow=flow, skill=skill)


def document_source(entry: Entry, document: str) -> str:
    """Give the path of the source of a document that sits beside a flow's README."""
    return os.path.join(entry.folder, document + MARKDOWN_SUFFIX)


def keep_line(context, entry: Entry) -> str:
    """Give the line that tells the agent to keep a flow for the session once it is selected."""
    return KEEP_LINE.format(command=run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, SELECT_SCRIPT, [entry.name]))


def flow_body(context, entry: Entry) -> str:
    """Build the body of a flow's skill: its README, then when to start it, how to keep it, its start and end documents when they hold text, and last the line that the flow wins over every other piece of content. The content step writes the two documents' paths as those of their copies."""
    parts = [entry.fields["body"].strip(), SELECTION_LINE, keep_line(context, entry)]
    for document, line in ((START_DOCUMENT, START_LINE), (END_DOCUMENT, END_LINE)):
        if entry.fields[DOCUMENTS_FIELD].get(document, "").strip():
            parts.append(line.format(path=document_source(entry, document)))
    parts.append(WINS_LINE)
    return "\n\n".join(part for part in parts if part)


def flow_skill(context, entry: Entry) -> dict:
    """Build the handed skill of a flow, its texts known to the content steps as the flow's README."""
    return build_skill(
        flow_skill_name(entry.name),
        entry.fields["description"],
        flow_body(context, entry),
        brand_keys=brand_keys_of(entry.fields[WIRING_KEY]),
        text_name=part_name(entry.name, README_DOCUMENT),
        content_type=FLOWS_CONTENT_TYPE,
        module_folder=context.places.module_folders[entry.module],
        folder=entry.folder,
        kind=MAIN_KIND,
    )


def skills_of_flow(context, entry: Entry) -> List[dict]:
    """Build the handed skill of each skill of a flow that goes to the main session, the brand, and the platform of the wiring, its body ending with the line that keeps the flow."""
    skills = [Entry(part_name(entry.name, name), entry.module, fields, os.path.join(entry.folder, SKILLS_FIELD, name)) for name, fields in sorted(entry.fields[SKILLS_FIELD].items())]
    names = {part_name(entry.name, name): own_skill_name(entry.name, name) for name in entry.fields[SKILLS_FIELD]}
    handed = []
    for skill in for_role(skills, MAIN_ROLE):
        if is_routed(skill, context.brand, context.platform):
            fields = {**skill.fields, "body": f"{skill.fields['body'].strip()}\n\n{keep_line(context, entry)}"}
            handed.append(handed_skill(names[skill.name], fields, context.places.module_folders[skill.module], skill.folder, FLOWS_CONTENT_TYPE, skill.name, STEP_KIND))
    return handed


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_flows(context) -> None:
    """Hand each routed flow and its skills, in name order."""
    for entry in flows_in_name_order(context.content):
        for skill in (flow_skill(context, entry), *skills_of_flow(context, entry)):
            context.handoffs.hand(SKILL, skill)
