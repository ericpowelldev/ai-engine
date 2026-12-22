"""Connectors file of the fixture module pantry for every brand: from the routed content it hands skills and a piece of the always-on text, marks each text once per run of its content step, and writes what the write phase receives."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

NOTES_TYPE = "notes"
ONCE_MARK = "<once>"
SEEN_FILE = "seen.json"

# CORE - HAND ---------------------------------------------------------------- #


def hand_from_content(context):
    """Hand one skill per routed note, as the note reads before the content steps, then a skill and an always-on piece of its own."""
    for entry in context.content.get(NOTES_TYPE, ()):
        body = entry.fields["body"] + " " + ONCE_MARK
        context.handoffs.hand(SKILL, build_skill(f"bake-{entry.name}", f"Bake {entry.name}.", body, input_hint="the loaf", brand_keys={"brandx": {"model": "small"}}))
    context.handoffs.hand(SKILL, build_skill("close-till", "Close the till of {{SHOP}} " + ONCE_MARK, "Count it."))
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text("Pantry first. " + ONCE_MARK, 5, NOTES_TYPE))


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def mark_once(text, facts, issues):
    """Add one `!` after each mark, so that a text run twice shows two."""
    return text.replace(ONCE_MARK, ONCE_MARK + "!")


# CORE - WRITE ---------------------------------------------------------------- #


def write_seen(context):
    """Write the skills and the pieces of the always-on text that the write phase receives."""
    texts = context.texts
    seen = {
        "skills": {name: [item.module, item.description, item.body, item.input, item.brand_keys] for name, item in texts.skills.items()},
        "replaced": [[item.name, item.module] for item in texts.replaced_skills],
        "always_on": texts.always_on,
        "always_on_pieces": [[item.module, item.content_type, item.text] for item in texts.always_on_pieces],
    }
    context.writer.write(SEEN_FILE, json.dumps(seen))


HAND = [hand_from_content]
WRITE = [write_seen]
CONTENT_STEPS = [mark_once]
