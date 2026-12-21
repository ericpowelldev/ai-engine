"""Connectors file of the fixture module pantry for every brand: from the routed content it hands procedures, a piece loaded on demand, and a piece of the always-on text, marks each text once per run of its content step, and writes what the write phase receives."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.procedure import PROCEDURE, build_procedure

# CONSTANTS ---------------------------------------------------------------- #

NOTES_TYPE = "notes"
ONCE_MARK = "<once>"
SEEN_FILE = "seen.json"

# CORE - HAND ---------------------------------------------------------------- #


def hand_from_content(context):
    """Hand one procedure per routed note, as the note reads before the content steps, then a procedure, a piece, and an always-on piece of its own."""
    for entry in context.content.get(NOTES_TYPE, ()):
        body = entry.fields["body"] + " " + ONCE_MARK
        context.handoffs.hand(PROCEDURE, build_procedure(f"bake-{entry.name}", f"Bake {entry.name}.", "architect", body, "the loaf", {"brandx": {"model": "small"}}))
    context.handoffs.hand(PROCEDURE, build_procedure("close-till", "Close the till of {{SHOP}} " + ONCE_MARK, None, "Count it."))
    context.handoffs.hand(ON_DEMAND_PIECE, build_on_demand_piece("proofing", NOTES_TYPE, "Proof in {{SHOP}} " + ONCE_MARK, "How dough is proofed.", ["*.dough"]))
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text("Pantry first. " + ONCE_MARK, 5, NOTES_TYPE))


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def mark_once(text, facts, issues):
    """Add one `!` after each mark, so that a text run twice shows two."""
    return text.replace(ONCE_MARK, ONCE_MARK + "!")


# CORE - WRITE ---------------------------------------------------------------- #


def write_seen(context):
    """Write the procedures, the pieces loaded on demand, and the pieces of the always-on text that the write phase receives."""
    contributions = context.contributions
    seen = {
        "procedures": {
            name: [item.module, item.description, item.body, item.input, item.brand_keys] for name, item in contributions.procedures.items()
        },
        "on_demand": [[item.content_type, item.name, item.module, item.description, item.body] for item in contributions.on_demand],
        "always_on": contributions.always_on,
        "always_on_pieces": [[item.module, item.content_type, item.text] for item in contributions.always_on_pieces],
    }
    context.writer.write(SEEN_FILE, json.dumps(seen))


HAND = [hand_from_content]
WRITE = [write_seen]
CONTENT_STEPS = [("fill", mark_once)]
