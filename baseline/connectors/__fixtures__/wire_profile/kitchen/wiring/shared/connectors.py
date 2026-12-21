"""Connectors file of the fixture module kitchen for every brand: it hands a piece of the always-on text and fills the shop's name in every text."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT

# CONSTANTS ---------------------------------------------------------------- #

SHOP_PLACEHOLDER = "{{SHOP}}"
SHOP_NAME = "the corner shop"

# CORE - ALWAYS-ON HANDOFF AND SHOP STEP ---------------------------------------------------------------- #


def hand_always_on(context):
    """Hand the kitchen's piece of the always-on text."""
    context.handoffs.hand(ALWAYS_ON_TEXT, {"text": "Greet each guest of {{SHOP}}. Closing is {{PROCEDURE:close-till}}.", "place": 10})


def fill_shop(text, facts, issues):
    """Fill the shop's name into a text."""
    return text.replace(SHOP_PLACEHOLDER, SHOP_NAME)


HAND = [hand_always_on]
CONTENT_STEPS = [("fill", fill_shop)]
