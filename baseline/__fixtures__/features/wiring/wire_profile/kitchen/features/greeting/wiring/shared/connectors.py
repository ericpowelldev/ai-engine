"""Connectors file of the fixture module kitchen for every brand: it hands a skill and a piece of the always-on text, and fills the shop's name in every text."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

SHOP_PLACEHOLDER = "{{SHOP}}"
SHOP_NAME = "the corner shop"

# CORE - HAND AND SHOP STEP ---------------------------------------------------------------- #


def hand_texts(context):
    """Hand the kitchen's skill and its piece of the always-on text."""
    context.handoffs.hand(SKILL, build_skill("close-till", "Close the till at the end of the day in {{SHOP}}.", "Count the till, and report the difference."))
    context.handoffs.hand(ALWAYS_ON_TEXT, {"text": "Greet each guest of {{SHOP}}. Closing is {{SKILL:close-till}}.", "place": 10})


def fill_shop(text, facts, issues):
    """Fill the shop's name into a text."""
    return text.replace(SHOP_PLACEHOLDER, SHOP_NAME)


HAND = [hand_texts]
CONTENT_STEPS = [fill_shop]
