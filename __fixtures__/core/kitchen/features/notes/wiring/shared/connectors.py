"""Connectors file of the fixture module for every brand: it hands each note as a skill, and a piece of the always-on text."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.content.entry import for_role
from baseline.features.content.route import MAIN_ROLE
from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "notes"
GREETING_TEXT = "Greet each guest. Closing is {{SKILL:close-till}}."

# CORE - HANDOFFS ---------------------------------------------------------------- #


def hand_notes(context):
    """Hand each note that goes to the main session as a skill."""
    for entry in for_role(context.content.get(CONTENT_TYPE, ()), MAIN_ROLE):
        fields = entry.fields
        context.handoffs.hand(SKILL, build_skill(entry.name, fields["description"], fields["body"], filetypes=fields["filetypes"], content_type=CONTENT_TYPE))


def hand_always_on(context):
    """Hand the kitchen's piece of the always-on text."""
    context.handoffs.hand(ALWAYS_ON_TEXT, {"text": GREETING_TEXT, "place": 10})


HAND = [hand_notes, hand_always_on]
