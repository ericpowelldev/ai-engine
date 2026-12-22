"""Connectors file of the fixture module order-book for every brand: it hands a skill, a flow with a skill of its own, and a piece of the always-on text, and writes every text of the session under the name that amendments find it by."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.documents.item import DOCUMENTS_FIELD, SKILLS_FIELD, part_name
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

BODY = "<!-- amendable: Tip -->\nBring the till sheet up to date.\n<!-- /amendable -->"

# CORE - HAND AND WRITE ---------------------------------------------------------------- #


def hand_texts(context):
    """Hand the skills and the piece of the always-on text."""
    context.handoffs.hand(SKILL, build_skill("wrap", "Wrap the day.", BODY))
    context.handoffs.hand(SKILL, build_skill("swap-day--swap", "Swap the loaves.", BODY))
    context.handoffs.hand(SKILL, build_skill("flow-swap-day", "Run a swap day.", BODY, text_name="swap-day--README"))
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(BODY, 5, "notes"))


def documents_of(name, fields):
    """Give each document of an item and of its skills by its name."""
    found = {part_name(name, document): text for document, text in fields.get(DOCUMENTS_FIELD, {}).items()}
    for skill, inner in fields.get(SKILLS_FIELD, {}).items():
        found.update(documents_of(part_name(name, skill), inner))
    return found


def write_seen(context):
    """Write each text of the session by its name."""
    texts = context.texts
    seen = {skill.text_name or name: skill.body for name, skill in texts.skills.items()}
    seen.update({piece.content_type: piece.text for piece in texts.always_on_pieces})
    for entry in texts.content["orders"]:
        seen.update(documents_of(entry.name, entry.fields))
    context.writer.write("seen.json", json.dumps(seen))


HAND = [hand_texts]
WRITE = [write_seen]
