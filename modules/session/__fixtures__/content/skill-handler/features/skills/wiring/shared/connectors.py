"""Connectors file of a fixture module that hands each skill of every loaded module."""

# IMPORTS ---------------------------------------------------------------- #

from lib.documents.skill_item import handed_skill
from lib.forms.skill import SKILL

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_skills(context) -> None:
    """Hand each skill, in load order."""
    for entry in context.content.get("skills", ()):
        context.handoffs.hand(SKILL, handed_skill(entry.name, entry.fields, context.places.module_folders[entry.module], entry.folder))


HAND = [hand_skills]
