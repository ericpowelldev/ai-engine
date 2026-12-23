"""The skills of every loaded module: each handed as a skill, its background documents written into the wired folder, and each pointer to one of them written as the path of that copy."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from baseline.features.content.entry import for_role
from baseline.features.content.route import MAIN_ROLE
from baseline.features.wired_folder.writer import PART_BODY, Load
from lib.documents.copies import DocumentCopy, point_to_copies, write_copies
from lib.documents.skill_item import handed_skill
from lib.forms.skill import DEFAULT_CONTENT_TYPE as CONTENT_TYPE, SKILL

# HELPERS ---------------------------------------------------------------- #


def document_load(entry, copy: DocumentCopy) -> Load:
    """Give the load of a background document of the skills, a body counted to the module of its skill."""
    return Load(CONTENT_TYPE, PART_BODY, entry.module, text=copy.text.strip(), added_chars=copy.added_chars)


# CORE - CONNECTORS ---------------------------------------------------------------- #


def hand_skills(context) -> None:
    """Hand each routed skill that goes to the main session, in load order."""
    for entry in for_role(context.content.get(CONTENT_TYPE, ()), MAIN_ROLE):
        context.handoffs.hand(SKILL, handed_skill(entry.name, entry.fields, context.places.module_folders[entry.module], entry.folder))


def point_to_skill_documents(text: str, facts, _issues) -> str:
    """Content step: write each pointer to a background document of a skill as the path of its copy."""
    return point_to_copies(text, facts.folder, facts.context, CONTENT_TYPE)


def write_skill_documents(context) -> None:
    """Write the copy of each background document of the skills, after the content steps."""
    write_copies(context, CONTENT_TYPE, document_load)
