"""The skills of every loaded module: each handed as a skill, its background documents written into the wired folder, and each pointer to one of them written as the path of that copy."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from baseline.features.content.entry import for_role
from baseline.features.content.route import MAIN_ROLE
from lib.documents.copies import point_to_copies, write_copies
from lib.documents.skill_item import handed_skill
from lib.forms.skill import DEFAULT_CONTENT_TYPE as CONTENT_TYPE, SKILL

# CORE - CONNECTORS ---------------------------------------------------------------- #


def hand_skills(context) -> None:
    """Hand each routed skill that goes to the main session, in load order."""
    for entry in for_role(context.content.get(CONTENT_TYPE, ()), MAIN_ROLE):
        context.handoffs.hand(SKILL, handed_skill(entry.name, entry.fields, context.places.module_folders[entry.module], entry.folder))


def point_to_skill_documents(text: str, facts, _issues) -> str:
    """Content step: write each pointer to a background document of a skill as the path of its copy."""
    return point_to_copies(text, facts.folder, facts.context.content.get(CONTENT_TYPE, ()), CONTENT_TYPE, facts.context.wired_folder)


def write_skill_documents(context) -> None:
    """Write the copy of each background document of the skills, after the content steps."""
    write_copies(context, CONTENT_TYPE)
