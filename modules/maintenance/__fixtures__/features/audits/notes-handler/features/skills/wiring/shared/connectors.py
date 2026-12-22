"""Connectors of the fixture module that handles skills: they hand each skill of the session."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from lib.documents.skill_item import handed_skill
from lib.forms.skill import SKILL

# CORE - HAND ---------------------------------------------------------------- #


def hand_skills(context):
    """Hand each skill of the session's content."""
    folders = {module.key: module.folder for module in context.modules}
    for entry in context.content.get("skills", ()):
        context.handoffs.hand(SKILL, handed_skill(entry.name, entry.fields, str(folders[entry.module]), str(Path(entry.folder))))


HAND = [hand_skills]
