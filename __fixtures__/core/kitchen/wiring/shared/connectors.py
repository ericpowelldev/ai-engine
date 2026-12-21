"""Connectors file of the fixture module for every brand: it hands a piece of the always-on text."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT

# CONSTANTS ---------------------------------------------------------------- #

GREETING_TEXT = "Greet each guest. Closing is {{PROCEDURE:close-till}}."

# CORE - ALWAYS-ON HANDOFF ---------------------------------------------------------------- #


def hand_always_on(context):
    """Hand the kitchen's piece of the always-on text."""
    context.handoffs.hand(ALWAYS_ON_TEXT, {"text": GREETING_TEXT, "place": 10})


HAND = [hand_always_on]
