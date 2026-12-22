"""Connectors file of the fixture module pantry for every brand: it hands each routed skill, and the skills of each trip, and writes the texts that the write phase receives."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os

from lib.documents.item import SKILLS_FIELD, part_name
from lib.forms.skill import SKILL, build_skill

# CORE - HAND AND WRITE ---------------------------------------------------------------- #


def hand_skills(context):
    """Hand each routed skill, and each skill of a trip, with the folder of its item."""
    for entry in context.content.get("skills", ()):
        context.handoffs.hand(SKILL, build_skill(entry.name, entry.fields["description"], entry.fields["body"], folder=entry.folder))
    for entry in context.content.get("trips", ()):
        for name, fields in entry.fields[SKILLS_FIELD].items():
            folder = os.path.join(entry.folder, SKILLS_FIELD, name)
            context.handoffs.hand(SKILL, build_skill(part_name(entry.name, name), fields["description"], fields["body"], content_type="trips", folder=folder))


def write_seen(context):
    """Write the body of each skill, and the fields of each entry of the routed content."""
    seen = {
        "skills": {name: skill.body for name, skill in context.texts.skills.items()},
        "content": {entry.name: entry.fields for entries in context.texts.content.values() for entry in entries},
    }
    context.writer.write("seen.json", json.dumps(seen))


HAND = [hand_skills]
WRITE = [write_seen]
