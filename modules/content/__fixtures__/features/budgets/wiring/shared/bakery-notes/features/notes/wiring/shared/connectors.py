"""Connectors file of a fixture module: it hands two skills and one piece of the always-on text of the content-type `instructions`."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL

# CONSTANTS ---------------------------------------------------------------- #

CLOSE_TILL = {
    "name": "close-till",
    "description": "Close the till at the end of the day.",
    "body": "Count the till, compare it with the day's sales, and report the difference.",
}
OPEN_TILL = {
    "name": "open-till",
    "description": "Open.",
    "body": "Count the float, write it in the book, and unlock the drawer for the day.",
}
GREETING = {"text": "Greet each guest by name.", "place": 10, "content_type": "instructions"}

# CORE - NOTES ---------------------------------------------------------------- #


def hand_notes(context) -> None:
    """Hand the two skills and the greeting."""
    for skill in (CLOSE_TILL, OPEN_TILL):
        context.handoffs.hand(SKILL, dict(skill))
    context.handoffs.hand(ALWAYS_ON_TEXT, dict(GREETING))


HAND = [hand_notes]
